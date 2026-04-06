from pathlib import Path
from typing import List

from app.state.schemas import PaperAnalysis, PaperMetadata


class BibTexExporter:
    """Generate BibTeX file from PaperAnalysis + PaperMetadata."""

    @staticmethod
    def _sanitize_key(text: str) -> str:
        return "".join(c for c in text if c.isalnum() or c == "_")[:20]

    def export(
        self,
        analyses: List[PaperAnalysis],
        papers: List[PaperMetadata],
        output_path: Path,
    ) -> Path:
        entries = []

        for analysis, paper in zip(analyses, papers):
            if analysis is None or paper is None:
                continue

            key = analysis.bibtex_key or self._sanitize_key(paper.title)
            analysis.bibtex_key = key

            authors = " and ".join(analysis.authors) if analysis.authors else "Unknown"
            journal = paper.venue or "arXiv"
            year = str(paper.year) if paper.year else "n.d."
            url = paper.url or paper.pdf_url or ""

            entry = f"""@article{{{key},
  title={{ {paper.title} }},
  author={{ {authors} }},
  journal={{ {journal} }},
  year={{ {year} }},
  url={{ {url} }}
}}"""
            entries.append(entry)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text("\n\n".join(entries), encoding="utf-8")
        return output_path