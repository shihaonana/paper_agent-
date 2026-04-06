from typing import List, Optional

from app.state.schemas import PaperAnalysis, PaperMetadata


class AnalysisPostprocessService:
    """Post-process analysis output to improve stability and completeness."""

    INVALID_TEXT_VALUES = {"", "none", "null", "n/a", "na", "unknown", "not specified"}

    def normalize_analysis(self, paper: PaperMetadata, analysis: PaperAnalysis) -> PaperAnalysis:
        analysis.innovation_points = self._normalize_list(analysis.innovation_points)
        analysis.experiment_methods = self._normalize_list(analysis.experiment_methods)
        analysis.datasets = self._normalize_list(analysis.datasets)

        analysis.problem_statement = self._normalize_text(analysis.problem_statement)
        analysis.solution_method = self._normalize_text(analysis.solution_method)
        analysis.results = self._normalize_text(analysis.results)
        analysis.limitations = self._normalize_text(analysis.limitations)
        analysis.ai_comment = self._normalize_text(analysis.ai_comment)

        analysis.results = self._repair_truncated_text(analysis.results)
        analysis.ai_comment = self._repair_truncated_text(analysis.ai_comment)

        analysis.ai_score = self._normalize_score(analysis.ai_score)
        if analysis.ai_score is None:
            analysis.ai_score = self._estimate_score(analysis)

        if not analysis.ai_comment or len(analysis.ai_comment) < 12:
            analysis.ai_comment = self._build_default_comment(analysis)

        if not analysis.citation_format:
            analysis.citation_format = self._build_simple_citation(paper)

        return analysis

    def _normalize_list(self, items: List[str]) -> List[str]:
        normalized = []
        seen = set()

        for item in items or []:
            text = str(item).strip()
            text = text.lstrip("-•").strip()

            if not text:
                continue

            lowered = text.lower()
            if lowered in self.INVALID_TEXT_VALUES:
                continue

            if lowered not in seen:
                seen.add(lowered)
                normalized.append(text)

        return normalized

    def _normalize_text(self, text: Optional[str]) -> Optional[str]:
        if text is None:
            return None
        cleaned = str(text).strip()
        if cleaned.lower() in self.INVALID_TEXT_VALUES:
            return None
        return cleaned or None

    def _repair_truncated_text(self, text: Optional[str]) -> Optional[str]:
        if not text:
            return text

        cleaned = text.strip()
        if cleaned[-1] not in {".", "。", "!", "！", "?", "？"}:
            cleaned += "."

        return cleaned

    def _normalize_score(self, score) -> Optional[float]:
        try:
            if score is None:
                return None
            value = float(score)
            if value < 0:
                value = 0.0
            if value > 10:
                value = 10.0
            return round(value, 1)
        except (TypeError, ValueError):
            return None

    def _estimate_score(self, analysis: PaperAnalysis) -> float:
        score = 5.5

        if analysis.problem_statement:
            score += 0.6
        if analysis.solution_method:
            score += 0.8
        if analysis.results:
            score += 0.7
        if len(analysis.innovation_points) >= 2:
            score += 0.8
        elif len(analysis.innovation_points) == 1:
            score += 0.4

        if len(analysis.experiment_methods) >= 2:
            score += 0.6
        elif len(analysis.experiment_methods) == 1:
            score += 0.3

        if len(analysis.datasets) >= 1:
            score += 0.5

        if analysis.limitations:
            score += 0.2

        if score > 9.5:
            score = 9.5

        return round(score, 1)

    def _build_default_comment(self, analysis: PaperAnalysis) -> str:
        innovation_count = len(analysis.innovation_points)
        experiment_count = len(analysis.experiment_methods)
        dataset_count = len(analysis.datasets)

        if analysis.ai_score is not None and analysis.ai_score >= 8.5:
            level = "贡献较强"
        elif analysis.ai_score is not None and analysis.ai_score >= 7.0:
            level = "工作较扎实"
        else:
            level = "信息有限但有一定研究价值"

        parts = [level]

        if innovation_count > 0:
            parts.append(f"包含 {innovation_count} 个较明确创新点")
        if experiment_count > 0:
            parts.append(f"实验设计信息 {experiment_count} 项")
        if dataset_count > 0:
            parts.append(f"涉及数据集 {dataset_count} 项")

        return "；".join(parts) + "。"

    def _build_simple_citation(self, paper: PaperMetadata) -> str:
        author_names = [author.name for author in paper.authors]
        authors_text = ", ".join(author_names) if author_names else "Unknown Author"
        year_text = str(paper.year) if paper.year else "n.d."
        venue_text = paper.venue if paper.venue else "Unknown Venue"
        return f"{authors_text}. {paper.title}. {venue_text}, {year_text}."