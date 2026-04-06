import re
from typing import List, Set

from app.state.schemas import PaperMetadata


class RankingService:
    """Simple lexical ranking service for paper relevance."""

    STOPWORDS = {
        "a", "an", "the", "of", "for", "to", "in", "on", "and", "or", "with",
        "by", "from", "at", "as", "is", "are", "be", "this", "that", "using"
    }

    def normalize_query_terms(self, topic: str) -> List[str]:
        tokens = re.findall(r"[a-zA-Z0-9]+", topic.lower())
        terms = [token for token in tokens if token not in self.STOPWORDS and len(token) > 1]
        return terms

    def score_paper(self, topic: str, paper: PaperMetadata) -> float:
        query_terms = self.normalize_query_terms(topic)
        if not query_terms:
            return 0.0

        title_text = (paper.title or "").lower()
        abstract_text = (paper.abstract or "").lower()

        title_hits = 0
        abstract_hits = 0
        exact_phrase_bonus = 0.0

        for term in query_terms:
            if term in title_text:
                title_hits += 1
            if term in abstract_text:
                abstract_hits += 1

        normalized_topic = " ".join(query_terms)
        if normalized_topic and normalized_topic in title_text:
            exact_phrase_bonus += 3.0
        if normalized_topic and normalized_topic in abstract_text:
            exact_phrase_bonus += 1.5

        score = title_hits * 2.0 + abstract_hits * 1.0 + exact_phrase_bonus
        return round(score, 4)

    def rank_papers(self, topic: str, papers: List[PaperMetadata]) -> List[PaperMetadata]:
        ranked: List[PaperMetadata] = []

        for paper in papers:
            paper.relevance_score = self.score_paper(topic, paper)
            ranked.append(paper)

        ranked.sort(
            key=lambda x: (
                x.relevance_score if x.relevance_score is not None else 0.0,
                x.year if x.year is not None else 0
            ),
            reverse=True,
        )
        return ranked

    def deduplicate_by_title(self, papers: List[PaperMetadata]) -> List[PaperMetadata]:
        seen: Set[str] = set()
        deduped: List[PaperMetadata] = []

        for paper in papers:
            normalized_title = re.sub(r"\s+", " ", (paper.title or "").strip().lower())
            if normalized_title and normalized_title not in seen:
                seen.add(normalized_title)
                deduped.append(paper)

        return deduped