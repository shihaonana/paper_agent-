from typing import List

from app.state.schemas import PaperMetadata


class CitationFormatterTool:
    """Generate citation strings in multiple styles."""

    def format_all(self, paper: PaperMetadata) -> dict:
        return {
            "simple": self.format_simple(paper),
            "apa": self.format_apa(paper),
            "ieee": self.format_ieee(paper),
            "gbt": self.format_gbt(paper),
            "in_text": self.format_in_text(paper),
        }

    def format_simple(self, paper: PaperMetadata) -> str:
        authors_text = self._authors_joined(paper)
        year_text = str(paper.year) if paper.year else "n.d."
        venue_text = paper.venue if paper.venue else "Unknown Venue"
        return f"{authors_text}. {paper.title}. {venue_text}, {year_text}."

    def format_apa(self, paper: PaperMetadata) -> str:
        authors = self._authors_apa(paper)
        year_text = f"({paper.year})." if paper.year else "(n.d.)."
        venue_text = paper.venue if paper.venue else "arXiv"
        url_text = paper.url or paper.pdf_url or ""
        if url_text:
            return f"{authors} {year_text} {paper.title}. {venue_text}. {url_text}"
        return f"{authors} {year_text} {paper.title}. {venue_text}."

    def format_ieee(self, paper: PaperMetadata) -> str:
        authors = self._authors_joined(paper)
        year_text = str(paper.year) if paper.year else "n.d."
        venue_text = paper.venue if paper.venue else "arXiv"
        url_text = paper.url or paper.pdf_url
        base = f'{authors}, "{paper.title}," {venue_text}, {year_text}.'
        if url_text:
            base += f" [Online]. Available: {url_text}"
        return base

    def format_gbt(self, paper: PaperMetadata) -> str:
        authors = self._authors_gbt(paper)
        year_text = str(paper.year) if paper.year else "n.d."
        venue_text = paper.venue if paper.venue else "arXiv"
        url_text = paper.url or paper.pdf_url
        base = f"{authors}. {paper.title}[J/OL]. {venue_text}, {year_text}."
        if url_text:
            base += f" {url_text}"
        return base

    def format_in_text(self, paper: PaperMetadata) -> str:
        names = [author.name for author in paper.authors]
        year_text = str(paper.year) if paper.year else "n.d."

        if not names:
            return f"Unknown Author（{year_text}）"

        first_author = names[0].split()[-1]

        if len(names) == 1:
            return f"{first_author}（{year_text}）"
        elif len(names) == 2:
            second_author = names[1].split()[-1]
            return f"{first_author}和{second_author}（{year_text}）"
        else:
            return f"{first_author}等（{year_text}）"

    def _authors_joined(self, paper: PaperMetadata) -> str:
        names = [author.name for author in paper.authors]
        return ", ".join(names) if names else "Unknown Author"

    def _authors_apa(self, paper: PaperMetadata) -> str:
        names = [author.name for author in paper.authors]
        if not names:
            return "Unknown Author"

        formatted = [self._to_apa_name(name) for name in names[:20]]
        if len(formatted) == 1:
            return formatted[0]
        if len(formatted) <= 20:
            return ", ".join(formatted[:-1]) + ", & " + formatted[-1]
        return ", ".join(formatted[:19]) + ", ..."

    def _authors_gbt(self, paper: PaperMetadata) -> str:
        names = [author.name for author in paper.authors]
        if not names:
            return "Unknown Author"
        if len(names) <= 3:
            return ", ".join(names)
        return ", ".join(names[:3]) + ", et al"

    def _to_apa_name(self, full_name: str) -> str:
        parts = full_name.strip().split()
        if not parts:
            return full_name
        surname = parts[-1]
        initials: List[str] = []
        for given in parts[:-1]:
            if given:
                initials.append(given[0].upper() + ".")
        if initials:
            return f"{surname}, {' '.join(initials)}"
        return surname