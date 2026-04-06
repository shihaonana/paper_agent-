class RoutingService:
    """Route user requests into workflow mode and high-level task type."""

    def detect_mode(self, user_goal: str, question: str = "") -> str:
        """
        Decide which workflow mode to use.

        Modes:
        - search: only search papers
        - analyze: search + analyze
        - export: search + analyze + export
        - qa: full workflow, including higher-level writing/survey tasks
        """
        goal = (user_goal or "").strip().lower()
        question = (question or "").strip().lower()
        merged = f"{goal} {question}".strip()

        if not merged:
            return "qa"

        gap_keywords = [
            "研究空白", "研究缺口", "未解决", "没解决", "没有解决",
            "问题在哪里", "存在的问题", "open problem", "open problems",
            "research gap", "gap analysis", "limitations", "不足"
        ]

        related_work_keywords = [
            "related work", "相关工作", "文献综述", "综述", "研究现状",
            "帮我写相关工作", "写related work"
        ]

        method_survey_keywords = [
            "怎么做", "别人怎么做", "有哪些做法", "怎么改", "改法",
            "池化", "蒸馏", "反思机制", "位置编码", "损失函数",
            "模块设计", "方法调研", "method survey", "survey a method",
            "模块怎么改", "有哪些变体", "用了哪些领域", "有什么效果"
        ]

        export_keywords = [
            "excel", "表格", "导出", "xlsx", "sheet", "bibtex", ".bib"
        ]

        analyze_keywords = [
            "分析", "创新点", "方法", "结果", "数据集", "实验"
        ]

        search_keywords = [
            "搜索", "检索", "找论文", "查论文", "搜论文"
        ]

        # High-level tasks should go through full workflow
        if any(keyword in merged for keyword in gap_keywords):
            return "qa"

        if any(keyword in merged for keyword in related_work_keywords):
            return "qa"

        if any(keyword in merged for keyword in method_survey_keywords):
            return "qa"

        if any(keyword in merged for keyword in export_keywords):
            return "export"

        if any(keyword in merged for keyword in analyze_keywords):
            return "analyze"

        if any(keyword in merged for keyword in search_keywords):
            return "search"

        return "qa"

    def detect_all(self, user_goal: str, question: str = "") -> dict:
        return {
            "mode": self.detect_mode(user_goal, question),
            "task_type": self.detect_task_type(user_goal, question),
        }

    def detect_task_type(self, user_goal: str, question: str = "") -> str:
        """
        Decide which high-level task the user actually wants.

        Task types:
        - gap_analysis
        - related_work
        - method_survey
        - general_qa
        """
        goal = (user_goal or "").strip().lower()
        question = (question or "").strip().lower()
        merged = f"{goal} {question}".strip()

        if not merged:
            return "general_qa"

        gap_keywords = [
            "研究空白", "研究缺口", "未解决", "没解决", "没有解决",
            "问题在哪里", "存在的问题", "open problem", "open problems",
            "research gap", "gap analysis", "limitations", "不足"
        ]

        related_work_keywords = [
            "related work", "相关工作", "文献综述", "综述", "研究现状",
            "帮我写相关工作", "写related work"
        ]

        method_survey_keywords = [
            "怎么做", "别人怎么做", "有哪些做法", "怎么改", "改法",
            "池化", "蒸馏", "反思机制", "位置编码", "损失函数",
            "模块设计", "方法调研", "method survey", "survey a method",
            "模块怎么改", "有哪些变体", "用了哪些领域", "有什么效果"
        ]

        if any(keyword in merged for keyword in gap_keywords):
            return "gap_analysis"

        if any(keyword in merged for keyword in related_work_keywords):
            return "related_work"

        if any(keyword in merged for keyword in method_survey_keywords):
            return "method_survey"

        return "general_qa"