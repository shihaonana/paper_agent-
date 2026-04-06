from typing import List, Optional

from app.services.llm_service import LLMService
from app.state.schemas import PaperAnalysis, PaperMetadata


class WritingQATool:
    """Answer academic writing questions based on current searched/analyzed papers."""

    def __init__(self) -> None:
        self.llm_service = LLMService()

    def answer(
        self,
        topic: str,
        question: str,
        papers: List[PaperMetadata],
        analyses: List[Optional[PaperAnalysis]],
    ) -> str:
        context = self._build_context(papers, analyses)

        system_prompt = (
            "You are an academic writing assistant. "
            "Answer the user's question based only on the provided paper metadata and analysis context. "
            "Do not fabricate citations or claims beyond the provided context. "
            "Use clear academic-style Chinese. "
            "When generating related work, organize papers by thematic groups inferred from the provided order. "
            "For related work output, provide: "
            "1) 分组标题, "
            "2) 每组的代表论文与核心思想, "
            "3) 一段可直接写进论文正文的中文 related work 草稿. "
            "Be concrete and reference paper titles when useful."
        )

        user_prompt = f"""
研究主题：
{topic}

用户问题：
{question}

当前论文上下文：
{context}

请高质量回答，不要只给空泛结构。
如果适合，直接给出可以写进论文正文的中文段落草稿。
""".strip()

        return self.llm_service.generate_text(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )

    def _build_context(
        self,
        papers: List[PaperMetadata],
        analyses: List[Optional[PaperAnalysis]],
    ) -> str:
        blocks = []

        for idx, paper in enumerate(papers, start=1):
            analysis = analyses[idx - 1] if idx - 1 < len(analyses) else None

            block = [
                f"论文 {idx}",
                f"标题: {paper.title}",
                f"作者: {', '.join([author.name for author in paper.authors]) if paper.authors else 'Unknown'}",
                f"年份: {paper.year}",
                f"来源: {paper.source}",
                f"Venue: {paper.venue}",
                f"摘要: {paper.abstract}",
                f"相关性分数: {paper.relevance_score}",
            ]

            if analysis is not None:
                block.extend([
                    f"问题: {analysis.problem_statement}",
                    f"方法: {analysis.solution_method}",
                    f"创新点: {' | '.join(analysis.innovation_points) if analysis.innovation_points else ''}",
                    f"实验手段: {' | '.join(analysis.experiment_methods) if analysis.experiment_methods else ''}",
                    f"数据集: {' | '.join(analysis.datasets) if analysis.datasets else ''}",
                    f"结果: {analysis.results}",
                    f"局限性: {analysis.limitations}",
                    f"AI评分: {analysis.ai_score}",
                    f"AI评价: {analysis.ai_comment}",
                    f"引用格式: {analysis.citation_format}",
                ])

            blocks.append("\n".join(block))

        return "\n\n".join(blocks)