from collections import defaultdict
from typing import Dict, List, Optional, Tuple

from app.services.llm_service import LLMService
from app.state.schemas import PaperAnalysis, PaperMetadata


class RelatedWorkWriter:
    """Generate grouped related work text based on clustered papers."""

    def __init__(self) -> None:
        self.llm_service = LLMService()

    def generate(
        self,
        topic: str,
        papers: List[PaperMetadata],
        analyses: List[Optional[PaperAnalysis]],
        output_language: str = "zh",
        output_depth: str = "standard",
        citation_style: str = "author_year",
        output_format: str = "markdown",
    ) -> str:
        grouped = self._group_by_cluster(papers, analyses)
        if not grouped:
            return "当前没有可用于生成 Related Work 的论文分析结果。"

        sections: List[str] = []
        ordered_labels = sorted(grouped.keys())

        for idx, label in enumerate(ordered_labels, start=1):
            pairs = grouped[label]
            title = self._generate_section_title(
                topic=topic,
                pairs=pairs,
                section_index=idx,
                output_language=output_language,
            )
            paragraph = self._generate_section_paragraph(
                topic=topic,
                section_title=title,
                pairs=pairs,
                output_language=output_language,
                output_depth=output_depth,
                citation_style=citation_style,
            )
            references = self._generate_section_references(
                pairs=pairs,
                output_language=output_language,
            )

            if output_format == "markdown":
                if output_language == "en":
                    sections.append(f"### {title}\n\n{paragraph}\n\nReferences in this subsection:\n{references}")
                else:
                    sections.append(f"### {title}\n\n{paragraph}\n\n本节涉及文献：\n{references}")
            else:
                if output_language == "en":
                    sections.append(f"{title}\n\n{paragraph}\n\nReferences in this subsection:\n{references}")
                else:
                    sections.append(f"{title}\n\n{paragraph}\n\n本节涉及文献：\n{references}")

        summary = self._generate_overall_summary(
            topic=topic,
            grouped=grouped,
            output_language=output_language,
            output_depth=output_depth,
        )

        if output_language == "en":
            title_prefix = "## Related Work" if output_format == "markdown" else "Related Work"
        else:
            title_prefix = "## Related Work" if output_format == "markdown" else "Related Work"

        body = f"{summary}\n\n" + "\n\n".join(sections)

        if output_format == "plain_text":
            return f"{title_prefix}\n\n{body}"

        return f"{title_prefix}\n\n{body}"

    def _group_by_cluster(
        self,
        papers: List[PaperMetadata],
        analyses: List[Optional[PaperAnalysis]],
    ) -> Dict[int, List[Tuple[PaperMetadata, PaperAnalysis]]]:
        grouped: Dict[int, List[Tuple[PaperMetadata, PaperAnalysis]]] = defaultdict(list)

        for paper, analysis in zip(papers, analyses):
            if paper is None or analysis is None:
                continue
            label = paper.cluster_label if paper.cluster_label is not None else 0
            grouped[label].append((paper, analysis))

        return grouped

    def _generate_section_title(
        self,
        topic: str,
        pairs: List[Tuple[PaperMetadata, PaperAnalysis]],
        section_index: int,
        output_language: str = "zh",
    ) -> str:
        context_lines = []
        for paper, analysis in pairs[:4]:
            context_lines.append(
                f"标题: {paper.title}\n"
                f"问题: {analysis.problem_statement}\n"
                f"方法: {analysis.solution_method}\n"
                f"创新点: {', '.join(analysis.innovation_points[:3])}"
            )

        if output_language == "en":
            system_prompt = (
                "You are an academic writing assistant. "
                "Generate one concise English subsection title for a related work group. "
                "The title should be academic, short, and thematic. "
                "Return plain text only."
            )
            user_prompt = f"""
Research topic:
{topic}

Paper group context:
{chr(10).join(context_lines)}

Requirements:
1. Generate one English subsection title
2. Do not use 'Group 1/2/3'
3. Keep it under 8 words
4. Reflect the common method or application direction
""".strip()
        else:
            system_prompt = (
                "You are an academic writing assistant. "
                "Generate one concise Chinese subsection title for a related work group. "
                "The title should be academic, short, and thematic. "
                "Return plain text only."
            )
            user_prompt = f"""
研究主题：
{topic}

当前论文组信息：
{chr(10).join(context_lines)}

要求：
1. 生成一个中文小标题
2. 不要使用“研究主题1/2/3”
3. 不要超过15个汉字
4. 尽量体现该组论文共同方法或应用方向
""".strip()

        try:
            title = self.llm_service.generate_text(system_prompt, user_prompt).strip()
            title = title.replace("#", "").replace('"', "").strip()
            if title:
                return title
        except Exception:
            pass

        return f"相关研究方向{section_index}" if output_language == "zh" else f"Research Direction {section_index}"

    def _generate_section_paragraph(
        self,
        topic: str,
        section_title: str,
        pairs: List[Tuple[PaperMetadata, PaperAnalysis]],
        output_language: str = "zh",
        output_depth: str = "standard",
        citation_style: str = "author_year",
    ) -> str:
        context_blocks = []

        for idx, (paper, analysis) in enumerate(pairs[:5], start=1):
            citation_text = analysis.in_text_citation or f"[{idx}]"
            context_blocks.append(
                f"标题: {paper.title}\n"
                f"文内引用: {citation_text}\n"
                f"问题: {analysis.problem_statement}\n"
                f"方法: {analysis.solution_method}\n"
                f"创新点: {', '.join(analysis.innovation_points[:3])}\n"
                f"结果: {analysis.results}"
            )

        if output_depth == "brief":
            length_range = "100~160"
        elif output_depth == "deep":
            length_range = "180~280"
        else:
            length_range = "140~220"

        if output_language == "en":
            language_instruction = "Use formal academic English."
            citation_instruction = (
                "Use numeric citation placeholders like [1], [2] when appropriate."
                if citation_style == "numeric"
                else "Use the provided author-year citation forms naturally."
            )
            system_prompt = (
                "You are an academic writing assistant. "
                "Write one related work paragraph for a paper subsection. "
                "It must be formal and suitable for direct use in an academic paper. "
                f"{language_instruction} "
                f"{citation_instruction} "
                "Do not fabricate information beyond the provided context."
            )
            user_prompt = f"""
Research topic:
{topic}

Current subsection title:
{section_title}

Current paper-group context:
{chr(10).join(context_blocks)}

Requirements:
1. Write one related work paragraph
2. Length: {length_range} words
3. First summarize the direction, then compare representative papers
4. Use the provided in-text citations naturally
5. Do not use bullet points
""".strip()
        else:
            language_instruction = "Use formal academic Chinese."
            citation_instruction = (
                "Use numeric citation placeholders like [1], [2] when appropriate."
                if citation_style == "numeric"
                else "Use the provided author-year in-text citation forms naturally."
            )
            system_prompt = (
                "You are an academic writing assistant. "
                "Write one Chinese related work paragraph for a paper subsection. "
                "It must be formal, concise, and suitable for direct use in an academic paper. "
                f"{language_instruction} "
                f"{citation_instruction} "
                "Do not fabricate information beyond the provided context."
            )
            user_prompt = f"""
总体研究主题：
{topic}

当前小节标题：
{section_title}

当前分组论文信息：
{chr(10).join(context_blocks)}

写作要求：
1. 输出一段中文 related work 正文
2. 长度控制在 {length_range} 字
3. 先概括该方向，再点到代表论文及其差异
4. 尽量自然使用提供的文内引用
5. 不要使用列表
""".strip()

        return self.llm_service.generate_text(system_prompt, user_prompt).strip()

    def _generate_section_references(
        self,
        pairs: List[Tuple[PaperMetadata, PaperAnalysis]],
        output_language: str = "zh",
    ) -> str:
        lines = []
        for idx, (_, analysis) in enumerate(pairs, start=1):
            citation = analysis.citation_gbt or analysis.citation_format or analysis.title
            if output_language == "en":
                lines.append(f"{idx}. {citation}")
            else:
                lines.append(f"{idx}. {citation}")
        return "\n".join(lines)

    def _generate_overall_summary(
        self,
        topic: str,
        grouped: Dict[int, List[Tuple[PaperMetadata, PaperAnalysis]]],
        output_language: str = "zh",
        output_depth: str = "standard",
    ) -> str:
        pieces = []
        for label in sorted(grouped.keys()):
            titles = [paper.title for paper, _ in grouped[label][:3]]
            pieces.append(f"第{label + 1}组包含：{'；'.join(titles)}")

        if output_depth == "brief":
            length_range = "60~100"
        elif output_depth == "deep":
            length_range = "120~180"
        else:
            length_range = "80~140"

        if output_language == "en":
            system_prompt = (
                "You are an academic writing assistant. "
                "Write one short opening paragraph for a Related Work section in English. "
                "It should summarize the major categories of prior work."
            )
            user_prompt = f"""
Research topic:
{topic}

Grouped overview:
{chr(10).join(pieces)}

Requirements:
1. Write one English opening paragraph
2. Length: {length_range} words
3. Summarize the main categories of prior work
4. Do not use bullet points
""".strip()
        else:
            system_prompt = (
                "You are an academic writing assistant. "
                "Write one short opening paragraph for a Related Work section in Chinese. "
                "It should summarize the major categories of prior work."
            )
            user_prompt = f"""
研究主题：
{topic}

分组概况：
{chr(10).join(pieces)}

要求：
1. 输出一段中文开头段
2. 长度控制在 {length_range} 字
3. 总结该主题下已有工作的几个主要方向
4. 不要使用列表
""".strip()

        return self.llm_service.generate_text(system_prompt, user_prompt).strip()