from typing import List, Optional

from app.services.llm_service import LLMService
from app.state.schemas import PaperAnalysis, PaperMetadata


class ResearchGapFinder:
    """Find unsolved or insufficiently solved problems in a research area."""

    def __init__(self) -> None:
        self.llm_service = LLMService()

    def generate(
        self,
        topic: str,
        papers: List[PaperMetadata],
        analyses: List[Optional[PaperAnalysis]],
    ) -> str:
        context = self._build_context(papers, analyses)

        system_prompt = (
            "You are a research gap analysis assistant. "
            "Your task is to identify which problems in a field remain unsolved, "
            "insufficiently solved, or repeatedly mentioned but not well addressed. "
            "Base your answer only on the provided context. "
            "Use formal academic Chinese. "
            "Do not fabricate claims beyond the context."
        )

        user_prompt = f"""
研究主题：
{topic}

论文上下文：
{context}

请输出以下内容，并使用中文小标题组织：

1. 当前该领域主要研究问题
2. 主流解决思路
3. 目前仍未解决好或解决不充分的问题
4. 这些问题为什么仍然困难
5. 值得继续研究的潜在切入点（3-5条）

要求：
- 语言风格像论文调研总结
- 明确区分“已被广泛研究”和“仍存在空白”的部分
- 尽量提炼跨论文重复出现的问题
- 输出长度控制在 500~900 字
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

            lines = [
                f"论文 {idx}",
                f"标题: {paper.title}",
                f"年份: {paper.year}",
                f"来源: {paper.source}",
                f"摘要: {paper.abstract}",
            ]

            if analysis is not None:
                lines.extend([
                    f"问题: {analysis.problem_statement}",
                    f"方法: {analysis.solution_method}",
                    f"创新点: {' | '.join(analysis.innovation_points) if analysis.innovation_points else ''}",
                    f"实验手段: {' | '.join(analysis.experiment_methods) if analysis.experiment_methods else ''}",
                    f"数据集: {' | '.join(analysis.datasets) if analysis.datasets else ''}",
                    f"结果: {analysis.results}",
                    f"局限性: {analysis.limitations}",
                    f"AI评价: {analysis.ai_comment}",
                ])

            blocks.append("\n".join(lines))

        return "\n\n".join(blocks)