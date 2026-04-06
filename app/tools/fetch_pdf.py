import logging
import re
from pathlib import Path
from typing import Optional

import httpx

from app.state.schemas import PaperMetadata

logger = logging.getLogger(__name__)


class PDFFetchTool:
    """Download paper PDFs to local storage."""

    def __init__(self, timeout: float = 30.0) -> None:
        self.timeout = timeout

    def download_pdf(self, paper: PaperMetadata, output_dir: Path) -> Optional[Path]:
        if not paper.pdf_url:
            logger.info("Skipping PDF download because pdf_url is empty: %s", paper.title)
            return None

        output_dir.mkdir(parents=True, exist_ok=True)

        safe_name = self._safe_filename(paper.title)
        output_path = output_dir / f"{safe_name}.pdf"

        if output_path.exists() and output_path.stat().st_size > 0:
            logger.info("PDF already exists: %s", output_path)
            return output_path

        logger.info("Downloading PDF for paper: %s", paper.title)

        try:
            with httpx.Client(timeout=self.timeout, follow_redirects=True) as client:
                response = client.get(paper.pdf_url)
                response.raise_for_status()

            output_path.write_bytes(response.content)
            logger.info("PDF downloaded successfully: %s", output_path)
            return output_path
        except Exception as exc:
            logger.exception("Failed to download PDF for %s: %s", paper.title, exc)
            return None

    def _safe_filename(self, text: str) -> str:
        text = re.sub(r"[\\/:*?\"<>|]+", "_", text)
        text = re.sub(r"\s+", "_", text.strip())
        return text[:120] if text else "paper"