import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer

from app.config import get_settings
from app.graph.async_utils import run_coroutine_sync
from app.services.output_style_service import OutputStyleService
from app.services.routing_service import RoutingService
from app.services.search_service import SearchService
from app.state.schemas import PaperAnalysis, PaperMetadata
from app.tools.analyze_paper import PaperAnalyzeTool
from app.tools.bibtex_exporter import BibTexExporter
from app.tools.export_excel import ExcelExportTool
from app.tools.fetch_pdf import PDFFetchTool
from app.tools.method_survey_tool import MethodSurveyTool
from app.tools.parse_pdf import PDFParseTool
from app.tools.related_work_writer import RelatedWorkWriter
from app.tools.research_gap_writer import ResearchGapWriter
from app.tools.writing_qa import WritingQATool

logger = logging.getLogger(__name__)


def _ensure_messages(state: Dict[str, Any]) -> None:
    if "messages" not in state or state["messages"] is None:
        state["messages"] = []


def _is_terminated(state: Dict[str, Any]) -> bool:
    return bool(state.get("is_terminated", False))


def route_node(state: Dict[str, Any]) -> Dict[str, Any]:
    _ensure_messages(state)

    routing_service = RoutingService()
    output_style_service = OutputStyleService()

    if state.get("mode") in {"search", "analyze", "export", "qa"}:
        state["messages"].append(f"已使用指定模式：{state['mode']}")
    else:
        detected_mode = routing_service.detect_mode(
            state.get("user_goal", ""),
            state.get("question", ""),
        )
        state["mode"] = detected_mode
        state["messages"].append(f"已根据用户目标自动路由到模式：{detected_mode}")

    state["output_language"] = output_style_service.detect_language(
        state.get("user_goal", ""),
        state.get("question", ""),
    )
    state["output_depth"] = output_style_service.detect_depth(
        state.get("user_goal", ""),
        state.get("question", ""),
    )
    state["citation_style"] = output_style_service.detect_citation_style(
        state.get("user_goal", ""),
        state.get("question", ""),
    )
    state["output_format"] = output_style_service.detect_output_format(
        state.get("user_goal", ""),
        state.get("question", ""),
    )

    state["messages"].append(
        f"输出设置：language={state['output_language']}, "
        f"depth={state['output_depth']}, "
        f"citation={state['citation_style']}, "
        f"format={state['output_format']}"
    )
    return state


def search_node(state: Dict[str, Any]) -> Dict[str, Any]:
    settings = get_settings()
    search_service = SearchService()

    topic = state["topic"]
    logger.info("Graph node: search_node topic=%s", topic)

    papers = run_coroutine_sync(
        search_service.search_papers(
            topic=topic,
            max_results=settings.max_papers_per_topic,
        )
    )

    _ensure_messages(state)
    state["papers"] = [paper.model_dump() for paper in papers]
    state["messages"].append(f"已检索到 {len(papers)} 篇论文。")

    if len(papers) == 0:
        state["is_terminated"] = True
        state["messages"].append("未检索到论文，工作流提前结束。")

    return state


def fetch_fulltext_node(state: Dict[str, Any]) -> Dict[str, Any]:
    if _is_terminated(state):
        return state

    settings = get_settings()
    pdf_fetch_tool = PDFFetchTool()
    pdf_parse_tool = PDFParseTool()

    logger.info("Graph node: fetch_fulltext_node topic=%s", state["topic"])

    papers = state.get("papers", [])
    pdf_dir = Path(settings.data_dir) / "pdfs"

    updated_papers = []
    parsed_count = 0

    for idx, paper_dict in enumerate(papers, start=1):
        paper = PaperMetadata.model_validate(paper_dict)

        if idx <= settings.analyze_top_k:
            pdf_path = pdf_fetch_tool.download_pdf(paper, pdf_dir)
            if pdf_path:
                paper.local_pdf_path = str(pdf_path)
                parsed_text = pdf_parse_tool.extract_text(pdf_path)
                if parsed_text:
                    paper.parsed_text = parsed_text
                    parsed_count += 1

        updated_papers.append(paper.model_dump())

    _ensure_messages(state)
    state["papers"] = updated_papers
    state["messages"].append(f"已下载并解析 {parsed_count} 篇论文的全文片段。")
    return state


def analyze_node(state: Dict[str, Any]) -> Dict[str, Any]:
    if _is_terminated(state):
        return state

    settings = get_settings()
    analyze_tool = PaperAnalyzeTool()
    routing_service = RoutingService()

    logger.info("Graph node: analyze_node topic=%s", state["topic"])

    task_type = routing_service.detect_task_type(
        state.get("user_goal", ""),
        state.get("question", ""),
    )

    dynamic_top_k = settings.analyze_top_k
    if task_type == "gap_analysis":
        dynamic_top_k = max(settings.analyze_top_k, 6)
    elif task_type == "related_work":
        dynamic_top_k = max(settings.analyze_top_k, 5)
    elif task_type == "method_survey":
        dynamic_top_k = max(settings.analyze_top_k, 8)

    analyses: List[Optional[Dict[str, Any]]] = []
    papers = state.get("papers", [])

    for idx, paper_dict in enumerate(papers, start=1):
        paper = PaperMetadata.model_validate(paper_dict)

        if idx <= dynamic_top_k:
            analysis = analyze_tool.analyze(paper)
            analyses.append(analysis.model_dump())
        else:
            analyses.append(None)

    _ensure_messages(state)
    state["analyses"] = analyses
    state["messages"].append(f"已完成前 {min(dynamic_top_k, len(papers))} 篇论文分析。")
    return state


def clustering_node(state: Dict[str, Any]) -> Dict[str, Any]:
    if _is_terminated(state):
        return state

    logger.info("Graph node: clustering_node topic=%s", state["topic"])

    papers = [PaperMetadata.model_validate(p) for p in state.get("papers", [])]
    if not papers:
        _ensure_messages(state)
        state["messages"].append("没有论文可聚类，跳过聚类。")
        return state

    corpus = [f"{paper.title} {paper.abstract or ''}" for paper in papers]

    cluster_count = min(3, len(corpus))
    if cluster_count <= 1:
        for paper in papers:
            paper.cluster_label = 0
    else:
        vectorizer = TfidfVectorizer(stop_words="english")
        x = vectorizer.fit_transform(corpus)
        model = KMeans(n_clusters=cluster_count, random_state=42, n_init=10)
        labels = model.fit_predict(x)

        for paper, label in zip(papers, labels):
            paper.cluster_label = int(label)

    state["papers"] = [paper.model_dump() for paper in papers]
    _ensure_messages(state)
    state["messages"].append(f"已完成论文聚类，共 {cluster_count} 类。")
    return state


def export_node(state: Dict[str, Any]) -> Dict[str, Any]:
    if _is_terminated(state):
        return state

    settings = get_settings()
    export_tool = ExcelExportTool()

    logger.info("Graph node: export_node topic=%s", state["topic"])

    papers = [PaperMetadata.model_validate(p) for p in state.get("papers", [])]
    analyses = [
        PaperAnalysis.model_validate(a) if a is not None else None
        for a in state.get("analyses", [])
    ]

    safe_topic = "_".join(state["topic"].strip().split())[:50]
    output_path = Path(settings.data_dir) / f"{safe_topic}_paper_analysis.xlsx"

    final_output_path = export_tool.export(
        papers=papers,
        analyses=analyses,
        output_path=output_path,
    )

    _ensure_messages(state)
    state["output_excel_path"] = str(final_output_path.resolve())
    state["messages"].append(f"已导出 Excel：{state['output_excel_path']}")
    return state


def bibtex_node(state: Dict[str, Any]) -> Dict[str, Any]:
    if _is_terminated(state):
        return state

    analyses = [
        PaperAnalysis.model_validate(a)
        for a in state.get("analyses", [])
        if a is not None
    ]
    papers = [
        PaperMetadata.model_validate(p)
        for p in state.get("papers", [])
        if p is not None
    ]

    if not analyses or not papers:
        _ensure_messages(state)
        state["messages"].append("没有分析结果，BibTeX 文件未生成。")
        return state

    output_path = Path("data") / "papers.bib"
    exporter = BibTexExporter()
    exporter.export(
        analyses=analyses,
        papers=papers[:len(analyses)],
        output_path=output_path,
    )

    _ensure_messages(state)
    state["messages"].append(f"已导出 BibTeX 文件：{output_path.resolve()}")
    return state


def gap_node(state: Dict[str, Any]) -> Dict[str, Any]:
    if _is_terminated(state):
        return state

    routing_service = RoutingService()
    task_type = routing_service.detect_task_type(
        state.get("user_goal", ""),
        state.get("question", ""),
    )

    if task_type != "gap_analysis":
        logger.info("Graph node: gap_node skipped because task is not gap_analysis.")
        return state

    logger.info("Graph node: gap_node topic=%s", state["topic"])

    papers = [PaperMetadata.model_validate(p) for p in state.get("papers", [])]
    analyses = [
        PaperAnalysis.model_validate(a) if a is not None else None
        for a in state.get("analyses", [])
    ]

    writer = ResearchGapWriter()
    gap_text = writer.generate(
        topic=state["topic"],
        papers=papers,
        analyses=analyses,
        output_language=state.get("output_language", "zh"),
        output_depth=state.get("output_depth", "standard"),
        output_format=state.get("output_format", "markdown"),
    )

    _ensure_messages(state)
    state["qa_answer"] = gap_text
    state["messages"].append("已完成研究空白分析。")
    return state


def method_survey_node(state: Dict[str, Any]) -> Dict[str, Any]:
    if _is_terminated(state):
        return state

    routing_service = RoutingService()
    task_type = routing_service.detect_task_type(
        state.get("user_goal", ""),
        state.get("question", ""),
    )

    if task_type != "method_survey":
        logger.info("Graph node: method_survey_node skipped because task is not method_survey.")
        return state

    logger.info("Graph node: method_survey_node topic=%s", state["topic"])

    papers = [PaperMetadata.model_validate(p) for p in state.get("papers", [])]
    analyses = [
        PaperAnalysis.model_validate(a) if a is not None else None
        for a in state.get("analyses", [])
    ]

    paired = [(p, a) for p, a in zip(papers, analyses) if a is not None]
    papers = [p for p, _ in paired]
    analyses = [a for _, a in paired]

    tool = MethodSurveyTool()
    survey_text = tool.generate(
        topic=state["topic"],
        user_goal=state.get("user_goal", ""),
        question=state.get("question", ""),
        papers=papers,
        analyses=analyses,
        output_language=state.get("output_language", "zh"),
        output_depth=state.get("output_depth", "standard"),
        output_format=state.get("output_format", "markdown"),
    )

    _ensure_messages(state)
    state["qa_answer"] = survey_text
    state["messages"].append("已完成方法专项调研。")
    return state


def qa_node(state: Dict[str, Any]) -> Dict[str, Any]:
    if _is_terminated(state):
        return state

    if state.get("qa_answer"):
        logger.info("Graph node: qa_node skipped because answer already exists.")
        return state

    question = state.get("question")
    if not question:
        logger.info("Graph node: qa_node skipped because no question provided.")
        return state

    logger.info("Graph node: qa_node question=%s", question)

    routing_service = RoutingService()
    task_type = routing_service.detect_task_type(
        state.get("user_goal", ""),
        state.get("question", ""),
    )

    papers = [PaperMetadata.model_validate(p) for p in state.get("papers", [])]
    analyses = [
        PaperAnalysis.model_validate(a) if a is not None else None
        for a in state.get("analyses", [])
    ]

    paired = list(zip(papers, analyses))
    paired.sort(
        key=lambda x: (
            x[0].cluster_label if x[0].cluster_label is not None else 999,
            -(x[0].year or 0),
        )
    )

    sorted_papers = [p for p, _ in paired]
    sorted_analyses = [a for _, a in paired]

    if task_type == "related_work":
        writer = RelatedWorkWriter()
        answer = writer.generate(
            topic=state["topic"],
            papers=sorted_papers,
            analyses=sorted_analyses,
            output_language=state.get("output_language", "zh"),
            output_depth=state.get("output_depth", "standard"),
            citation_style=state.get("citation_style", "author_year"),
            output_format=state.get("output_format", "markdown"),
        )
    else:
        qa_tool = WritingQATool()
        answer = qa_tool.answer(
            topic=state["topic"],
            question=question,
            papers=sorted_papers,
            analyses=sorted_analyses,
        )

    _ensure_messages(state)
    state["qa_answer"] = answer
    state["messages"].append("已完成论文写作问答。")
    return state