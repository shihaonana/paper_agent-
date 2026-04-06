from pathlib import Path
from typing import List
from app.state.schemas import PaperAnalysis

class BibTexExporter:
    """Generate BibTeX file from PaperAnalysis."""

    @staticmethod
    def _sanitize_key(text: str) -> str:
        return "".join(c for c in text if c.isalnum() or c in "_")[:20]

    def export(self, analyses: List[PaperAnalysis], output_path: Path) -> Path:
        entries = []
        for a in analyses:
            if not a:
                continue
            key = a.bibtex_key or self._sanitize_key(a.title)
            a.bibtex_key = key
            authors = " and ".join(a.authors) if a.authors else "Unknown"
            journal = a.citation_gbt or "arXiv"
            url = a.url or a.pdf_url or ""
            year = str(a.year) if hasattr(a, "year") and a.year else "n.d."
            entry = f"""@article{{{key},
  title={{ {a.title} }},
  author={{ {authors} }},
  journal={{ {journal} }},
  year={{ {year} }},
  url={{ {url} }}
}}"""
            entries.append(entry)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text("\n\n".join(entries), encoding="utf-8")
        return output_path