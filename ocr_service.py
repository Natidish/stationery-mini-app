from google import genai
from google.genai import types


class StationeryAIService:
    def __init__(self, api_key: str, model: str = "gemini-2.5-flash"):
        self.client = genai.Client(api_key=api_key)
        self.model = model

    def extract_text_from_image(self, image_bytes: bytes, mime_type: str = "image/jpeg") -> str:
        prompt = (
            "You are an expert OCR and transcription assistant for Ethiopian stationery and typing shops. "
            "Carefully read the image, which may contain handwritten or printed Amharic (Ge'ez script), "
            "English, or mixed text, tables, or forms. "
            "Rules:\n"
            "1. Output ONLY the transcribed editable text—no introductory or concluding commentary.\n"
            "2. Preserve line breaks, headings, and lists clearly.\n"
            "3. Fix obvious spelling or punctuation issues only when clearly intended, without inventing missing facts.\n"
            "4. If a word or character is illegible, mark it as [የማይነበብ / illegible]."
        )

        response = self.client.models.generate_content(
            model=self.model,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                prompt,
            ],
            config=types.GenerateContentConfig(
                temperature=0.1,
            ),
        )
        return (response.text or "").strip()

    def generate_document_from_template(self, template_key: str, details: str) -> str:
        templates = {
            "job_application": (
                "Create a formal, well-structured Job Application Letter (የስራ ማመልከቻ ደብዳቤ) in Amharic "
                "(or English if the user's details are in English) using the provided details. "
                "Include clear placeholders like [ቀን], [ስም], [ስልክ], [ኢሜይል] where needed."
            ),
            "house_rental": (
                "Create a clear, structured House Rental Agreement draft (የቤት ኪራይ ውል ረቂቅ) in Amharic "
                "using the provided details, covering landlord, tenant, property location, monthly rent, "
                "start date, payment terms, and signature lines."
            ),
            "cv_draft": (
                "Create a clean, professional CV / Resume draft (ሲቪ / CV) organized into Summary, "
                "Education, Skills/Experience, and Contact sections based on the user's input."
            ),
        }

        instruction = templates.get(
            template_key,
            "Create a clean, formal document based on the user's details.",
        )

        prompt = (
            f"{instruction}\n\n"
            f"User Details:\n{details}\n\n"
            "Output only the ready-to-edit document text."
        )

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.3,
            ),
        )
        return (response.text or "").strip()
