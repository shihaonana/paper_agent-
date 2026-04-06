from typing import List, Optional

from app.services.llm_service import LLMService
from app.state.schemas import PaperAnalysis, PaperMetadata


class MethodSurveyTool:
    """Survey how a specific method evolves, is modified, and is applied across papers."""

    def __init__(self) -> None:
        self.llm_service = LLMService()

    def generate(
        self,
        topic: str,
        user_goal: str,
        question: str,
        papers: List[PaperMetadata],
        analyses: List[Optional[PaperAnalysis]],
        output_language: str = "zh",
        output_depth: str = "standard",
        output_format: str = "markdown",
    ) -> str:
        method_name = self._infer_method_name(user_goal, question)
        context = self._build_context(papers, analyses)

        if output_depth == "brief":
            taxonomy_count = 3
            domain_count = 3
            gap_count = 3
        elif output_depth == "deep":
            taxonomy_count = 6
            domain_count = 5
            gap_count = 5
        else:
            taxonomy_count = 4
            domain_count = 4
            gap_count = 4

        overview = self._write_method_overview(topic, method_name, context, output_language)
        taxonomy = self._write_method_taxonomy(topic, method_name, context, output_language, taxonomy_count)
        domains = self._write_application_map(topic, method_name, context, output_language, domain_count)
        effects = self._write_effects(topic, method_name, context, output_language)
        limitations = self._write_limitations(topic, method_name, context, output_language)
        gaps = self._write_open_gaps(topic, method_name, context, output_language, gap_count)

        if output_language == "en":
            result = (
                f"## Method Evolution Survey: {method_name}\n\n" if output_format == "markdown" else f"Method Evolution Survey: {method_name}\n\n"
            ) + (
                "### 1. Basic Form\n" if output_format == "markdown" else "1. Basic Form\n"
            ) + (
                f"{overview}\n\n"
                + ("### 2. Common Variant Categories\n" if output_format == "markdown" else "2. Common Variant Categories\n")
                + f"{taxonomy}\n\n"
                + ("### 3. Application Domains and Task Mapping\n" if output_format == "markdown" else "3. Application Domains and Task Mapping\n")
                + f"{domains}\n\n"
                + ("### 4. Typical Effects\n" if output_format == "markdown" else "4. Typical Effects\n")
                + f"{effects}\n\n"
                + ("### 5. Current Limitations\n" if output_format == "markdown" else "5. Current Limitations\n")
                + f"{limitations}\n\n"
                + ("### 6. Potential Research Gaps\n" if output_format == "markdown" else "6. Potential Research Gaps\n")
                + f"{gaps}"
            )
        else:
            result = (
                f"## 方法演化调研：{method_name}\n\n" if output_format == "markdown" else f"方法演化调研：{method_name}\n\n"
            ) + (
                "### 1. 方法基础形式\n" if output_format == "markdown" else "1. 方法基础形式\n"
            ) + (
                f"{overview}\n\n"
                + ("### 2. 常见改法分类\n" if output_format == "markdown" else "2. 常见改法分类\n")
                + f"{taxonomy}\n\n"
                + ("### 3. 应用领域与任务映射\n" if output_format == "markdown" else "3. 应用领域与任务映射\n")
                + f"{domains}\n\n"
                + ("### 4. 典型效果\n" if output_format == "markdown" else "4. 典型效果\n")
                + f"{effects}\n\n"
                + ("### 5. 当前不足\n" if output_format == "markdown" else "5. 当前不足\n")
                + f"{limitations}\n\n"
                + ("### 6. 潜在研究空白\n" if output_format == "markdown" else "6. 潜在研究空白\n")
                + f"{gaps}"
            )

        return result

    def _infer_method_name(self, user_goal: str, question: str) -> str:
        merged = f"{user_goal} {question}".strip()
        if not merged:
            return "目标方法"

        system_prompt = (
            "You are an academic survey assistant. "
            "Extract the main method, module, or technique name from the user's request. "
            "Return only a short Chinese phrase or original method name."
        )
        user_prompt = f"""
用户请求：
{merged}

请提取用户真正想调研的方法名称。
要求：
1. 只返回方法名
2. 不要解释
3. 尽量简短
""".strip()

        try:
            result = self.llm_service.generate_text(system_prompt, user_prompt).strip()
            result = result.replace("方法：", "").replace("method:", "").strip()
            return result if result else "目标方法"
        except Exception:
            return "目标方法"

    def _write_method_overview(self, topic: str, method_name: str, context: str, output_language: str) -> str:
        if output_language == "en":
            system_prompt = (
                "You are an academic method survey assistant. "
                "Summarize the basic form, core role, and motivation of a target method. "
                "Use formal academic English."
            )
            user_prompt = f"""
Research topic:
{topic}

Method name:
{method_name}

Paper context:
{context}

Task:
Summarize the basic form, major role, and motivation of this method.

Requirements:
1. Write one paragraph in English
2. Length: 100~160 words
3. Stay close to the provided context
""".strip()
        else:
            system_prompt = (
                "You are an academic method survey assistant. "
                "Summarize the basic form, core role, and motivation of a target method. "
                "Use formal academic Chinese."
            )
            user_prompt = f"""
研究主题：
{topic}

方法名：
{method_name}

论文上下文：
{context}

任务：
概括该方法的基础形式、主要作用和研究动机。

要求：
1. 输出一段中文正文
2. 长度控制在 100~160 字
3. 尽量贴合上下文
""".strip()
        return self.llm_service.generate_text(system_prompt, user_prompt).strip()

    def _write_method_taxonomy(self, topic: str, method_name: str, context: str, output_language: str, taxonomy_count: int) -> str:
        if output_language == "en":
            system_prompt = (
                "You are an academic method survey assistant. "
                "Organize the common variants of a target method into a taxonomy. "
                "Use formal academic English and concise numbered points. "
                "Each point should include category name and the problem it addresses."
            )
            user_prompt = f"""
Research topic:
{topic}

Method name:
{method_name}

Paper context:
{context}

Task:
Summarize the common variant categories of this method.

Requirements:
1. Output {taxonomy_count} numbered points in English
2. Each point should include: category name + what problem it addresses
3. Keep each point short
""".strip()
        else:
            system_prompt = (
                "You are an academic method survey assistant. "
                "Organize the common variants of a target method into a taxonomy. "
                "Use formal academic Chinese and concise numbered points. "
                "Each point should include: category name + what problem it addresses."
            )
            user_prompt = f"""
研究主题：
{topic}

方法名：
{method_name}

论文上下文：
{context}

任务：
总结该方法的常见改法分类。

要求：
1. 输出 {taxonomy_count} 条中文要点
2. 每条 1-2 句话
3. 每条格式尽量像：类别名：说明
4. 每条都说明这种改法主要解决什么问题
5. 不要写太长
""".strip()
        return self.llm_service.generate_text(system_prompt, user_prompt).strip()

    def _write_application_map(self, topic: str, method_name: str, context: str, output_language: str, domain_count: int) -> str:
        if output_language == "en":
            system_prompt = (
                "You are an academic method survey assistant. "
                "Summarize the major application domains and task mappings of a target method. "
                "Use formal academic English and concise grouped points."
            )
            user_prompt = f"""
Research topic:
{topic}

Method name:
{method_name}

Paper context:
{context}

Task:
Summarize application domains, tasks, and usage scenarios of this method.

Requirements:
1. Output up to {domain_count} numbered points in English
2. Each point should include domain/task + method usage
3. Highlight differences across domains
""".strip()
        else:
            system_prompt = (
                "You are an academic method survey assistant. "
                "Summarize the major application domains and task mappings of a target method. "
                "Use formal academic Chinese and concise grouped points."
            )
            user_prompt = f"""
研究主题：
{topic}

方法名：
{method_name}

论文上下文：
{context}

任务：
总结该方法被应用到哪些领域、任务和场景。

要求：
1. 输出 {domain_count} 条以内中文要点
2. 每条包含“领域/任务 + 方法用途”
3. 尽量体现不同领域之间的差异
4. 不要只罗列领域名
""".strip()
        return self.llm_service.generate_text(system_prompt, user_prompt).strip()

    def _write_effects(self, topic: str, method_name: str, context: str, output_language: str) -> str:
        if output_language == "en":
            system_prompt = (
                "You are an academic method survey assistant. "
                "Summarize the typical benefits and observed performance effects of a target method. "
                "Use formal academic English."
            )
            user_prompt = f"""
Research topic:
{topic}

Method name:
{method_name}

Paper context:
{context}

Task:
Summarize the typical effects of this method.

Requirements:
1. Write one paragraph in English
2. Length: 100~180 words
3. Focus on common gains such as accuracy, robustness, generalization, efficiency, or information preservation
""".strip()
        else:
            system_prompt = (
                "You are an academic method survey assistant. "
                "Summarize the typical benefits and observed performance effects of a target method. "
                "Use formal academic Chinese."
            )
            user_prompt = f"""
研究主题：
{topic}

方法名：
{method_name}

论文上下文：
{context}

任务：
总结该方法通常带来的效果。

要求：
1. 输出一段中文正文
2. 长度控制在 100~180 字
3. 尽量提炼共同收益，如精度、鲁棒性、泛化、参数量、信息保留等
""".strip()
        return self.llm_service.generate_text(system_prompt, user_prompt).strip()

    def _write_limitations(self, topic: str, method_name: str, context: str, output_language: str) -> str:
        if output_language == "en":
            system_prompt = (
                "You are an academic method survey assistant. "
                "Summarize the current limitations of a target method family. "
                "Use formal academic English. Focus on repeated weaknesses and generalization issues."
            )
            user_prompt = f"""
Research topic:
{topic}

Method name:
{method_name}

Paper context:
{context}

Task:
Summarize the current limitations of this method family.

Requirements:
1. Write one paragraph in English
2. Length: 120~180 words
3. Focus on common limitations rather than repeating one paper
""".strip()
        else:
            system_prompt = (
                "You are an academic method survey assistant. "
                "Summarize the current limitations of a target method family. "
                "Use formal academic Chinese. Focus on repeated weaknesses and generalization issues."
            )
            user_prompt = f"""
研究主题：
{topic}

方法名：
{method_name}

论文上下文：
{context}

任务：
总结该方法目前仍然存在的不足。

要求：
1. 输出一段中文正文
2. 长度控制在 120~180 字
3. 不要只重复单篇论文的 limitation，尽量归纳共性问题
""".strip()
        return self.llm_service.generate_text(system_prompt, user_prompt).strip()

    def _write_open_gaps(self, topic: str, method_name: str, context: str, output_language: str, gap_count: int) -> str:
        if output_language == "en":
            system_prompt = (
                "You are an academic method survey assistant. "
                "Suggest open problems and research gaps for a target method family. "
                "Use formal academic English and concise numbered points."
            )
            user_prompt = f"""
Research topic:
{topic}

Method name:
{method_name}

Paper context:
{context}

Task:
Suggest promising open problems for this method family.

Requirements:
1. Output {gap_count} numbered points in English
2. Each point should be specific and actionable
3. Base suggestions on the observed limitations
""".strip()
        else:
            system_prompt = (
                "You are an academic method survey assistant. "
                "Suggest open problems and research gaps for a target method family. "
                "Use formal academic Chinese and concise numbered points."
            )
            user_prompt = f"""
研究主题：
{topic}

方法名：
{method_name}

论文上下文：
{context}

任务：
给出该方法未来值得继续研究的潜在空白。

要求：
1. 输出 {gap_count} 条中文要点
2. 每条 1 句话
3. 建议要尽量具体、可操作
4. 尽量基于现有不足提出延伸方向
5. 不要输出太长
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