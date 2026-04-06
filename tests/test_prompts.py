from app.prompts import load_prompt


def test_load_prompt_paper_analysis():
    text = load_prompt("paper_analysis.md")
    assert "论文信息" in text
    assert "{title}" in text
