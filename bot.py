import io
import logging
from telegram import (
    Update,
    ReplyKeyboardMarkup,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

from config import (
    BOT_TOKEN,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    SUPABASE_DB_URL,
    WEBHOOK_URL,
    WEBHOOK_SECRET,
    PORT,
)
from database import StationeryDatabase
from ocr_service import StationeryAIService

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

db = StationeryDatabase(SUPABASE_DB_URL)
ai_service = StationeryAIService(api_key=GEMINI_API_KEY, model=GEMINI_MODEL)

BTN_OCR = "📷 ፎቶ ወደ ጽሁፍ (OCR)"
BTN_TEMPLATES = "📝 ዝግጁ ቅጾች (Templates)"
BTN_HISTORY = "📂 የተቀመጡ ሰነዶች"
BTN_HELP = "ℹ️ አጠቃቀም"

MAIN_KEYBOARD = ReplyKeyboardMarkup(
    [
        [BTN_OCR, BTN_TEMPLATES],
        [BTN_HISTORY, BTN_HELP],
    ],
    resize_keyboard=True,
)


def _format_telegram_text(text: str, max_len: int = 3900) -> str:
    if len(text) <= max_len:
        return text
    return text[:max_len] + "\n\n... [ረጅም ጽሁፍ ስለሆነ ሙሉውን በ .txt ፋይል ተልኳል]"


async def _send_document_result(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    doc_id: int,
    title: str,
    content: str,
) -> None:
    message = update.effective_message
    if not message:
        return

    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("📄 እንደ .txt ፋይል አውርድ", callback_data=f"dl:{doc_id}"),
            ]
        ]
    )

    formatted = _format_telegram_text(content)
    await message.reply_text(
        f"✅ *{title}* (ID: #{doc_id})\n\n`{formatted}`",
        parse_mode="Markdown",
        reply_markup=keyboard,
    )


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user:
        db.upsert_user(user.id, user.username, user.full_name)

    context.user_data["mode"] = "ocr"
    context.user_data.pop("selected_template", None)

    welcome_text = (
        "እንኳን ወደ *የእስቴሽነሪ ረዳት (Stationery Smart Bot)* በደህና መጡ!\n\n"
        "ይህ ቦት በእጅ የተጻፈ ወረቀት ወይም ፎቶ በፍጥነት ወደ **Editable Text** ይቀይራል፣ "
        "እንዲሁም ዝግጁ ቅጾችን በቀላሉ ያዘጋጃል።\n\n"
        "• የእጅ ጽሁፍ ወይም ፎቶ በቀጥታ ይላኩልኝ።\n"
        "• ወይም ከታች ያሉትን ቁልፎች ይጠቀሙ።"
    )
    await update.effective_message.reply_text(
        welcome_text,
        parse_mode="Markdown",
        reply_markup=MAIN_KEYBOARD,
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    help_text = (
        "*የአጠቃቀም መመሪያ:*\n\n"
        "1️⃣ *ፎቶ ወደ ጽሁፍ (OCR):* በእጅ የተጻፈ ወይም የታተመ የአማርኛ/እንግሊዝኛ ወረቀት ፎቶ ይላኩ። ቦቱ ወደ ጽሁፍ ቀይሮ ያስቀምጣል።\n"
        "2️⃣ *ዝግጁ ቅጾች:* የስራ ማመልከቻ፣ የቤት ኪራይ ውል ወይም CV ለማዘጋጀት ቅጽ ይምረጡ እና መረጃውን ይላኩ።\n"
        "3️⃣ *የተቀመጡ ሰነዶች:* ቀደም ብለው የተሰሩ ጽሁፎችን መልሰው ማየት እና እንደ `.txt` ፋይል ማውረድ ይችላሉ።"
    )
    await update.effective_message.reply_text(help_text, parse_mode="Markdown", reply_markup=MAIN_KEYBOARD)


async def show_templates_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("💼 የስራ ማመልከቻ ደብዳቤ", callback_data="tpl:job_application")],
            [InlineKeyboardButton("🏠 የቤት ኪራይ ውል ረቂቅ", callback_data="tpl:house_rental")],
            [InlineKeyboardButton("📄 ሲቪ (CV) ረቂቅ", callback_data="tpl:cv_draft")],
        ]
    )
    await update.effective_message.reply_text(
        "እባክዎ የሚፈልጉትን ቅጽ ይምረጡ፦",
        reply_markup=keyboard,
    )


async def show_history(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not user:
        return

    docs = db.get_recent_documents(user.id, limit=5)
    if not docs:
        await update.effective_message.reply_text("እስካሁን የተቀመጠ ሰነድ የለም። ፎቶ ይላኩ ወይም ቅጽ ይጠቀሙ።")
        return

    buttons = []
    lines = ["*የቅርብ ጊዜ የተቀመጡ ሰነዶች:*\n"]
    for row in docs:
        created_str = str(row["created_at"])[:10]
        lines.append(f"• #{row['id']} — {row['title']} ({created_str})")
        buttons.append(
            [InlineKeyboardButton(f"ክፈት #{row['id']}: {row['title'][:25]}", callback_data=f"open:{row['id']}")]
        )

    await update.effective_message.reply_text(
        "\n".join(lines),
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(buttons),
    )


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    message = update.effective_message
    if not user or not message or not message.photo:
        return

    db.upsert_user(user.id, user.username, user.full_name)
    status_msg = await message.reply_text("⏳ ፎቶው እየተነበበ ነው... እባክዎ ትንሽ ይጠብቁ።")

    try:
        largest_photo = message.photo[-1]
        tg_file = await largest_photo.get_file()
        image_bytes = await tg_file.download_as_bytearray()

        extracted_text = ai_service.extract_text_from_image(
            image_bytes=bytes(image_bytes),
            mime_type="image/jpeg",
        )

        if not extracted_text:
            await status_msg.edit_text("❌ ከፎቶው ጽሁፍ ማውጣት አልተቻለም። እባክዎ ግልጽ ፎቶ እንደገና ይላኩ።")
            return

        doc_id = db.save_document(
            user_id=user.id,
            doc_type="ocr",
            title="OCR የተነበበ ጽሁፍ",
            content=extracted_text,
        )

        await status_msg.delete()
        await _send_document_result(
            update=update,
            context=context,
            doc_id=doc_id,
            title="OCR የተነበበ ጽሁፍ",
            content=extracted_text,
        )

    except Exception as exc:
        logger.exception("OCR error: %s", exc)
        await status_msg.edit_text("⚠️ ፎቶውን በማንበብ ላይ ስህተት አጋጥሟል። እባክዎ ቆይተው እንደገና ይሞክሩ።")


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    message = update.effective_message
    if not user or not message or not message.text:
        return

    db.upsert_user(user.id, user.username, user.full_name)
    text = message.text.strip()

    if text == BTN_OCR:
        context.user_data["mode"] = "ocr"
        context.user_data.pop("selected_template", None)
        await message.reply_text("📷 የእጅ ጽሁፍ ወይም የታተመ ወረቀት ፎቶ አሁን ይላኩልኝ።")
        return

    if text == BTN_TEMPLATES:
        await show_templates_menu(update, context)
        return

    if text == BTN_HISTORY:
        await show_history(update, context)
        return

    if text == BTN_HELP:
        await help_command(update, context)
        return

    selected_template = context.user_data.get("selected_template")
    if selected_template:
        status_msg = await message.reply_text("✍️ ሰነዱ እየተዘጋጀ ነው... እባክዎ ይጠብቁ።")
        try:
            doc_content = ai_service.generate_document_from_template(
                template_key=selected_template,
                details=text,
            )
            title_map = {
                "job_application": "የስራ ማመልከቻ ደብዳቤ",
                "house_rental": "የቤት ኪራይ ውል ረቂቅ",
                "cv_draft": "ሲቪ (CV) ረቂቅ",
            }
            title = title_map.get(selected_template, "የተዘጋጀ ሰነድ")
            doc_id = db.save_document(
                user_id=user.id,
                doc_type="template",
                title=title,
                content=doc_content,
            )
            context.user_data.pop("selected_template", None)
            await status_msg.delete()
            await _send_document_result(
                update=update,
                context=context,
                doc_id=doc_id,
                title=title,
                content=doc_content,
            )
        except Exception as exc:
            logger.exception("Template generation error: %s", exc)
            await status_msg.edit_text("⚠️ ሰነዱን በማዘጋጀት ላይ ስህተት አጋጥሟል። እንደገና ይሞክሩ።")
        return

    await message.reply_text(
        "ፎቶ ይላኩ ወይም ከታች ያሉትን ቁልፎች (*ፎቶ ወደ ጽሁፍ* / *ዝግጁ ቅጾች*) ይጠቀሙ።",
        parse_mode="Markdown",
        reply_markup=MAIN_KEYBOARD,
    )


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    user = update.effective_user
    if not query or not user or not query.data:
        return

    await query.answer()
    data = query.data

    if data.startswith("tpl:"):
        tpl_key = data.split(":", 1)[1]
        context.user_data["selected_template"] = tpl_key
        prompts = {
            "job_application": "💼 የስራ ማመልከቻ ለማዘጋጀት የሚከተሉትን መረጃዎች ይጻፉ፦\nስም፣ የሚያመለክቱበት የስራ መደብ፣ የድርጅቱ ስም፣ ትምህርት/ልምድ፣ ስልክ።",
            "house_rental": "🏠 የቤት ኪራይ ውል ለማዘጋጀት መረጃ ይጻፉ፦\nየአከራይ ስም፣ የተከራይ ስም፣ የቤቱ አድራሻ፣ ወርሃዊ ኪራይ፣ የሚጀምርበት ቀን።",
            "cv_draft": "📄 ሲቪ (CV) ለማዘጋጀት መረጃ ይጻፉ፦\nሙሉ ስም፣ አድራሻ/ስልክ፣ ትምህርት፣ የስራ ልምድ፣ ክህሎቶች።",
        }
        await query.message.reply_text(
            prompts.get(tpl_key, "እባክዎ ለሰነዱ የሚያስፈልጉ መረጃዎችን ይላኩ።")
        )
        return

    if data.startswith("open:"):
        doc_id = int(data.split(":", 1)[1])
        row = db.get_document_by_id(doc_id, user.id)
        if not row:
            await query.message.reply_text("ሰነዱ አልተገኘም።")
            return
        await _send_document_result(
            update=update,
            context=context,
            doc_id=row["id"],
            title=row["title"],
            content=row["content"],
        )
        return

    if data.startswith("dl:"):
        doc_id = int(data.split(":", 1)[1])
        row = db.get_document_by_id(doc_id, user.id)
        if not row:
            await query.message.reply_text("ፋይሉ አልተገኘም።")
            return

        file_buffer = io.BytesIO(row["content"].encode("utf-8"))
        file_buffer.name = f"document_{row['id']}.txt"
        await query.message.reply_document(
            document=file_buffer,
            filename=f"document_{row['id']}.txt",
            caption=f"📄 {row['title']} (#{row['id']})",
        )


def main() -> None:
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(CallbackQueryHandler(handle_callback))

    webhook_path = "webhook"
    full_webhook_url = f"{WEBHOOK_URL}/{webhook_path}"

    logger.info("Starting Stationery Smart Bot webhook on port %s -> %s", PORT, full_webhook_url)
    app.run_webhook(
        listen="0.0.0.0",
        port=PORT,
        url_path=webhook_path,
        webhook_url=full_webhook_url,
        secret_token=WEBHOOK_SECRET,
        allowed_updates=Update.ALL_TYPES,
    )


if __name__ == "__main__":
    main()
