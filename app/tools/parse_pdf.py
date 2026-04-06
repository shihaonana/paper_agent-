import logging
from pathlib import Path
from typing import Optional

from pypdf import PdfReader

logger = logging.getLogger(__name__)


class PDFParseTool:
    """Extract text from PDF files."""

    def extract_text(self, pdf_path: Path, max_chars: int = 5000) -> Optional[str]:
        if not pdf_path.exists():
            logger.warning("PDF file does not exist: %s", pdf_path)
            return None

        try:
            reader = PdfReader(str(pdf_path))
            text_parts = []

            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)

            full_text = "\n".join(text_parts).strip()
            if not full_text:
                logger.warning("No text extracted from PDF: %s", pdf_path)
                return None

            trimmed_text = full_text[:max_chars]
            logger.info("Extracted text from PDF: %s chars", len(trimmed_text))
            return trimmed_text
        except Exception as exc:
            logger.exception("Failed to parse PDF %s: %s", pdf_path, exc)
            return None