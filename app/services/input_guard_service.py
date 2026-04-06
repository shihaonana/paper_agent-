import re
from typing import Tuple


class InputGuardService:
    """Validate user input for topic and interactive workflow safety."""

    COMMAND_PATTERNS = [
        r"^python\s+-m\s+",
        r"^python\s+",
        r"^pip\s+install\s+",
        r"^conda\s+",
        r"^cd\s+",
        r"^dir$",
        r"^ls$",
        r"^D:\\",
        r"^C:\\",
        r"^/home/",
        r"^/mnt/",
    ]

    def validate_topic(self, topic: str) -> Tuple[bool, str]:
        cleaned = (topic or "").strip()

        if not cleaned:
            return False, "论文主题不能为空。"

        lowered = cleaned.lower()

        for pattern in self.COMMAND_PATTERNS:
            if re.match(pattern, lowered, re.IGNORECASE):
                return False, "你输入的内容看起来像命令行或路径，不像论文主题，请输入研究主题关键词。"

        if len(cleaned) < 3:
            return False, "论文主题过短，请输入更明确的研究主题。"

        return True, ""

    def normalize_goal(self, user_goal: str) -> str:
        return (user_goal or "").strip()