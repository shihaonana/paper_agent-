class OutputStyleService:
    """Infer output language, depth, citation style, and format from user requests."""

    def detect_language(self, user_goal: str, question: str = "") -> str:
        merged = f"{user_goal or ''} {question or ''}".lower()

        english_keywords = [
            "english", "in english", "英文", "英语", "英文版"
        ]
        if any(keyword in merged for keyword in english_keywords):
            return "en"

        return "zh"

    def detect_depth(self, user_goal: str, question: str = "") -> str:
        merged = f"{user_goal or ''} {question or ''}".lower()

        brief_keywords = ["简版", "简短", "简洁", "brief", "short"]
        deep_keywords = ["详细", "深度", "全面", "深入", "deep", "detailed"]

        if any(keyword in merged for keyword in brief_keywords):
            return "brief"
        if any(keyword in merged for keyword in deep_keywords):
            return "deep"

        return "standard"

    def detect_citation_style(self, user_goal: str, question: str = "") -> str:
        merged = f"{user_goal or ''} {question or ''}".lower()

        numeric_keywords = ["编号式", "数字引用", "[1]", "numeric", "numbered"]
        author_year_keywords = ["作者年份", "author-year", "author year"]

        if any(keyword in merged for keyword in numeric_keywords):
            return "numeric"
        if any(keyword in merged for keyword in author_year_keywords):
            return "author_year"

        return "author_year"

    def detect_output_format(self, user_goal: str, question: str = "") -> str:
        merged = f"{user_goal or ''} {question or ''}".lower()

        plain_keywords = ["纯文本", "plain text", "正文", "不要markdown", "no markdown"]
        markdown_keywords = ["markdown", "md"]

        if any(keyword in merged for keyword in plain_keywords):
            return "plain_text"
        if any(keyword in merged for keyword in markdown_keywords):
            return "markdown"

        return "markdown"