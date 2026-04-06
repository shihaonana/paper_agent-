import logging

from app.config import get_settings
from app.graph.workflow import build_paper_agent_workflow
from app.logging import setup_logging
from app.services.input_guard_service import InputGuardService
from app.state.schemas import WorkflowState


def main() -> None:
    settings = get_settings()
    setup_logging(settings.log_level)

    logger = logging.getLogger(__name__)
    logger.info("Paper Agent starting...")
    logger.info("Environment: %s", settings.app_env)
    logger.info("Model: %s", settings.model_name)
    logger.info("Data directory: %s", settings.data_dir.resolve())

    input_guard = InputGuardService()

    topic = input("请输入论文主题: ").strip()
    is_valid, error_message = input_guard.validate_topic(topic)
    if not is_valid:
        print(error_message)
        return

    print("\n请选择运行方式：")
    print("1. 手动选模式")
    print("2. 自动根据目标路由")

    run_style = input("请输入编号(1/2): ").strip()

    mode = None
    user_goal = None
    question = None

    if run_style == "1":
        print("\n请选择运行模式：")
        print("1. 只搜索")
        print("2. 搜索 + 分析")
        print("3. 搜索 + 分析 + 导出 Excel")
        print("4. 全流程（搜索 + 分析 + 导出 + 写作问答）")

        mode_map = {
            "1": "search",
            "2": "analyze",
            "3": "export",
            "4": "qa",
        }

        mode_input = input("请输入模式编号(1/2/3/4): ").strip()
        mode = mode_map.get(mode_input, "qa")

        if mode == "qa":
            question = input("请输入你的论文写作问题: ").strip() or None
    else:
        user_goal = input_guard.normalize_goal(
            input("请输入你的自然语言目标（可包含英文/简版/编号式引用等要求）: ").strip()
        )
        question = input("如果要问写作问题，请输入；否则直接回车: ").strip() or None

        if question and user_goal.lower() == topic.lower():
            user_goal = f"请基于这些论文回答写作问题：{question}"

    workflow = build_paper_agent_workflow()

    initial_state = WorkflowState(
        topic=topic,
        user_goal=user_goal,
        mode=mode or "",
        question=question,
    )

    result = workflow.invoke(initial_state.model_dump())
    final_state = WorkflowState.model_validate(result)

    print("\n========== 工作流执行日志 ==========")
    for idx, message in enumerate(final_state.messages, start=1):
        print(f"{idx}. {message}")

    if final_state.papers:
        print("\n========== 检索结果 ==========")
        for idx, paper in enumerate(final_state.papers, start=1):
            author_names = ", ".join([author.name for author in paper.authors]) if paper.authors else "Unknown"
            print(f"[{idx}] 标题: {paper.title}")
            print(f"    作者: {author_names}")
            print(f"    年份: {paper.year}")
            print(f"    来源: {paper.source}")
            print(f"    Venue: {paper.venue}")
            print(f"    DOI: {paper.doi}")
            print(f"    引用数: {paper.citation_count}")
            print(f"    相关性分数: {paper.relevance_score}")
            print(f"    聚类编号: {paper.cluster_label}")
            print(f"    链接: {paper.url}")
            print()

    if final_state.analyses:
        print("\n========== 分析结果 ==========")
        for idx, analysis in enumerate(final_state.analyses, start=1):
            if analysis is None:
                continue
            print(f"--- 分析 {idx} ---")
            print(f"标题: {analysis.title}")
            print(f"引用格式: {analysis.citation_format}")
            print(f"APA引用: {analysis.citation_apa}")
            print(f"IEEE引用: {analysis.citation_ieee}")
            print(f"GB/T引用: {analysis.citation_gbt}")
            print(f"文内引用: {analysis.in_text_citation}")
            print(f"问题: {analysis.problem_statement}")
            print(f"方法: {analysis.solution_method}")
            print(f"创新点: {analysis.innovation_points}")
            print(f"实验手段: {analysis.experiment_methods}")
            print(f"数据集: {analysis.datasets}")
            print(f"结果: {analysis.results}")
            print(f"局限性: {analysis.limitations}")
            print(f"AI评分: {analysis.ai_score}")
            print(f"AI评价: {analysis.ai_comment}")
            print()

    if final_state.output_excel_path:
        print("========== Excel 导出 ==========")
        print(final_state.output_excel_path)

    if final_state.qa_answer:
        print("\n========== 论文写作问答 ==========")
        print(final_state.qa_answer)

    print("\nPaper Agent workflow finished successfully.")


if __name__ == "__main__":
    main()