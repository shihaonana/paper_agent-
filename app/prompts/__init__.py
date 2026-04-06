"""大模型提示词模板。"""

from pathlib import Path

_PROMPTS_DIR = Path(__file__).resolve().parent


def load_prompt(name: str) -> str:
    """加载同目录下以 name 为文件名的模板（如 paper_analysis.md）。"""
    path = _PROMPTS_DIR / name
    return path.read_text(encoding="utf-8")
