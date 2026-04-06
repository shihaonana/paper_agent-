import logging
from typing import Any, Dict, List, Optional

from app.state.schemas import PaperAnalysis, PaperMetadata
from app.tools.citation_formatter import CitationFormatterTool
from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)


class PaperAnalyzeTool:
    """Analyze academic papers into a structured format."""

    def __init__(self) -> None:
        self.llm_service = LLMService()
        self.citation_formatter = CitationFormatterTool()

    def analyze(self, paper: PaperMetadata) -> PaperAnalysis:
        citations = self.citation_formatter.format_all(paper)

        try:
            system_prompt = self._build_system_prompt()
            user_prompt = self._build_user_prompt(paper)

            result = self.llm_service.generate_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
            )

            analysis = PaperAnalysis(
                title=paper.title,
                quartile_or_rank=paper.quartile_or_rank,
                authors=[author.name for author in paper.authors],
                citation_format=citations["simple"],
                citation_apa=citations["apa"],
                citation_ieee=citations["ieee"],
                citation_gbt=citations["gbt"],
                in_text_citation=citations["in_text"],
                bibtex_key=None,
                problem_statement=result.get("problem_statement"),
                solution_method=result.get("solution_method"),
                innovation_points=self._safe_list(result.get("innovation_points")),
                experiment_methods=self._safe_list(result.get("experiment_methods")),
                datasets=self._safe_list(result.get("datasets")),
                results=result.get("results"),
                limitations=result.get("limitations"),
                ai_score=self._safe_float(result.get("ai_score")),
                ai_comment=result.get("ai_comment"),
            )

            logger.info("Paper analyzed successfully: %s", paper.title)
            return analysis

        except Exception as exc:
            logger.exception("Paper analysis failed, fallback used: %s", paper.title)
            return self._build_fallback_analysis(paper, citations, str(exc))

    def _build_system_prompt(self) -> str:
        return (
            "You are an academic paper analysis assistant. "
            "Read the given paper metadata, abstract, and extracted text snippet. "
            "Return only a valid JSON object. "
            "Do not output markdown or code fences. "
            "Keep strings concise. "
            "If a field cannot be determined, use null or []."
        )

    def _build_user_prompt(self, paper: PaperMetadata) -> str:
        authors = ", ".join([author.name for author in paper.authors]) if paper.authors else "Unknown"
        abstract = paper.abstract or "None"
        fulltext = paper.parsed_text[:5000] if paper.parsed_text else "None"

        return f"""
Please analyze the following academic paper.

Title:
{paper.title}

Authors:
{authors}

Year:
{paper.year}

Venue:
{paper.venue}

Abstract:
{abstract}

Extracted Full Text Snippet:
{fulltext}

Return a JSON object with this exact schema:
{{
  "problem_statement": "short string or null",
  "solution_method": "short string or null",
  "innovation_points": ["short string", "..."],
  "experiment_methods": ["short string", "..."],
  "datasets": ["short string", "..."],
  "results": "short string or null",
  "limitations": "short string or null",
  "ai_score": 0-10 number,
  "ai_comment": "very short string"
}}

Hard limits:
- innovation_points: at most 3 items
- experiment_methods: at most 3 items
- datasets: at most 3 items
- results: under 25 words
- ai_comment: under 20 words
- output JSON only
""".strip()

    def _build_fallback_analysis(
        self,
        paper: PaperMetadata,
        citations: Dict[str, str],
        error_message: str,
    ) -> PaperAnalysis:
        abstract = paper.abstract or ""
        short_comment = "LLM parsing failed; fallback summary used."

        return PaperAnalysis(
            title=paper.title,
            quartile_or_rank=paper.quartile_or_rank,
            authors=[author.name for author in paper.authors],
            citation_format=citations["simple"],
            citation_apa=citations["apa"],
            citation_ieee=citations["ieee"],
            citation_gbt=citations["gbt"],
            in_text_citation=citations["in_text"],
            bibtex_key=None,
            problem_statement=self._fallback_problem_from_abstract(abstract),
            solution_method=self._fallback_method_from_abstract(abstract),
            innovation_points=[],
            experiment_methods=[],
            datasets=[],
            results=None,
            limitations="Automatic structured extraction failed.",
            ai_score=0.0,
            ai_comment=short_comment[:60],
        )

    def _fallback_problem_from_abstract(self, abstract: str) -> Optional[str]:
        if not abstract:
            return None
        return abstract[:180]

    def _fallback_method_from_abstract(self, abstract: str) -> Optional[str]:
        if not abstract:
            return None

        lowered = abstract.lower()
        markers = [
            "we propose",
            "we present",
            "this paper presents",
            "this study proposes",
            "we introduce",
        ]
        for marker in markers:
            idx = lowered.find(marker)
            if idx != -1:
                return abstract[idx:idx + 220]
        return None

    def _safe_list(self, value: Any) -> List[str]:
        if value is None:
            return []
        if isinstance(value, list):
            return [str(v).strip() for v in value if str(v).strip()]
        return [str(value).strip()] if str(value).strip() else []

    def _safe_float(self, value: Any) -> Optional[float]:
        if value is None:
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None