from typing import List, Optional

from app.services.llm_service import LLMService
from app.state.schemas import PaperAnalysis, PaperMetadata


class ResearchGapWriter:
    """Generate research-gap analysis in multiple stable sections."""

    def __init__(self) -> None:
        self.llm_service = LLMService()

    def generate(
        self,
        topic: str,
        papers: List[PaperMetadata],
        analyses: List[Optional[PaperAnalysis]],
        output_language: str = "zh",
        output_depth: str = "standard",
        output_format: str = "markdown",
    ) -> str:
        context = self._build_context(papers, analyses)

        if output_depth == "brief":
            main_len = "80~140"
            sol_len = "100~160"
            gap_len = "100~180"
        elif output_depth == "deep":
            main_len = "180~260"
            sol_len = "180~280"
            gap_len = "220~360"
        else:
            main_len = "120~220"
            sol_len = "150~260"
            gap_len = "180~320"

        section1 = self._write_main_problems(topic, context, output_language, main_len)
        section2 = self._write_main_solutions(topic, context, output_language, sol_len)
        section3 = self._write_open_gaps(topic, context, output_language, gap_len)
        section4 = self._write_research_directions(topic, context, output_language)

        if output_language == "en":
            sections = (
                "## Research Gap Analysis\n\n" if output_format == "markdown" else "Research Gap Analysis\n\n"
            ) + (
                "### 1. Main Research Problems\n" if output_format == "markdown" else "1. Main Research Problems\n"
            ) + (
                f"{section1}\n\n"
                + ("### 2. Main Solution Directions\n" if output_format == "markdown" else "2. Main Solution Directions\n")
                + f"{section2}\n\n"
                + ("### 3. Insufficiently Solved Problems\n" if output_format == "markdown" else "3. Insufficiently Solved Problems\n")
                + f"{section3}\n\n"
                + ("### 4. Potential Research Directions\n" if output_format == "markdown" else "4. Potential Research Directions\n")
                + f"{section4}"
            )
        else:
            sections = (
                "## 研究空白分析\n\n" if output_format == "markdown" else "研究空白分析\n\n"
            ) + (
                "### 1. 当前该领域主要研究问题\n" if output_format == "markdown" else "1. 当前该领域主要研究问题\n"
            ) + (
                f"{section1}\n\n"
                + ("### 2. 主流解决思路\n" if output_format == "markdown" else "2. 主流解决思路\n")
                + f"{section2}\n\n"
                + ("### 3. 目前仍未解决好或解决不充分的问题\n" if output_format == "markdown" else "3. 目前仍未解决好或解决不充分的问题\n")
                + f"{section3}\n\n"
                + ("### 4. 值得进一步研究的潜在切入点\n" if output_format == "markdown" else "4. 值得进一步研究的潜在切入点\n")
                + f"{section4}"
            )

        return sections

    def _write_main_problems(self, topic: str, context: str, output_language: str, length_range: str) -> str:
        if output_language == "en":
            system_prompt = (
                "You are a research gap analysis assistant. "
                "Summarize the main research problems in a field based only on the given context. "
                "Use formal academic English."
            )
            user_prompt = f"""
Research topic:
{topic}

Paper context:
{context}

Task:
Summarize the main research problems in this field.

Requirements:
1. Write one paragraph in English
2. Length: {length_range} words
3. Focus only on the main problems, not the solutions
""".strip()
        else:
            system_prompt = (
                "You are a research gap analysis assistant. "
                "Summarize the main research problems in a field based only on the given context. "
                "Use formal academic Chinese."
            )
            user_prompt = f"""
研究主题：
{topic}

论文上下文：
{context}

任务：
总结该领域当前主要研究问题。

要求：
1. 输出一段中文正文
2. 长度控制在 {length_range} 字
3. 只总结主要问题，不要写解决方案
""".strip()
        return self.llm_service.generate_text(system_prompt, user_prompt).strip()

    def _write_main_solutions(self, topic: str, context: str, output_language: str, length_range: str) -> str:
        if output_language == "en":
            system_prompt = (
                "You are a research gap analysis assistant. "
                "Summarize the mainstream solution directions in a field based only on the given context. "
                "Use formal academic English."
            )
            user_prompt = f"""
Research topic:
{topic}

Paper context:
{context}

Task:
Summarize the mainstream solution directions.

Requirements:
1. Write one paragraph in English
2. Length: {length_range} words
3. Focus on solution directions, not open gaps
""".strip()
        else:
            system_prompt = (
                "You are a research gap analysis assistant. "
                "Summarize the mainstream solution directions in a field based only on the given context. "
                "Use formal academic Chinese."
            )
            user_prompt = f"""
研究主题：
{topic}

论文上下文：
{context}

任务：
总结该领域主流解决思路。

要求：
1. 输出一段中文正文
2. 长度控制在 {length_range} 字
3. 只总结主流路线，不要写研究空白
""".strip()
        return self.llm_service.generate_text(system_prompt, user_prompt).strip()

    def _write_open_gaps(self, topic: str, context: str, output_language: str, length_range: str) -> str:
        if output_language == "en":
            system_prompt = (
                "You are a research gap analysis assistant. "
                "Identify what remains unsolved or insufficiently solved in a field. "
                "Use formal academic English. Focus on repeated weaknesses and unresolved issues."
            )
            user_prompt = f"""
Research topic:
{topic}

Paper context:
{context}

Task:
Analyze what remains unsolved or insufficiently solved.

Requirements:
1. Write one paragraph in English
2. Length: {length_range} words
3. Highlight repeated weaknesses across papers
4. Explain why these issues remain difficult
""".strip()
        else:
            system_prompt = (
                "You are a research gap analysis assistant. "
                "Identify what remains unsolved or insufficiently solved in a field. "
                "Use formal academic Chinese. Focus on repeated weaknesses and unresolved issues."
            )
            user_prompt = f"""
研究主题：
{topic}

论文上下文：
{context}

任务：
分析目前仍未解决好或解决不充分的问题。

要求：
1. 输出一段中文正文
2. 长度控制在 {length_range} 字
3. 尽量提炼跨论文重复出现的问题
4. 明确说明这些问题为什么仍然难
""".strip()
        return self.llm_service.generate_text(system_prompt, user_prompt).strip()

    def _write_research_directions(self, topic: str, context: str, output_language: str) -> str:
        if output_language == "en":
            system_prompt = (
                "You are a research gap analysis assistant. "
                "Suggest promising future research directions based only on the given context. "
                "Use formal academic English and concise numbered points."
            )
            user_prompt = f"""
Research topic:
{topic}

Paper context:
{context}

Task:
Suggest promising future research directions.

Requirements:
1. Output 3-5 concise numbered points in English
2. Each point should be actionable
3. Do not invent directions unsupported by context
""".strip()
        else:
            system_prompt = (
                "You are a research gap analysis assistant. "
                "Suggest promising future research directions based only on the given context. "
                "Use formal academic Chinese and concise numbered points."
            )
            user_prompt = f"""
研究主题：
{topic}

论文上下文：
{context}

任务：
给出值得进一步研究的潜在切入点。

要求：
1. 输出 3-5 条中文要点
2. 每条 1-2 句话
3. 不要编造脱离上下文的方向
4. 尽量让建议可操作
""".strip()
        return self.llm_service.generate_text(system_prompt, user_prompt).strip()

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