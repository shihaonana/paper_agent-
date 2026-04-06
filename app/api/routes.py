import logging
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.api.schemas import (
    AnalysisResponse,
    PaperResponse,
    RunRequest,
    RunResponse,
)
from app.graph.workflow import build_paper_agent_workflow
from app.state.schemas import WorkflowState

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["api"])


def _workflow_state_to_run_response(state: WorkflowState) -> RunResponse:
    """将内部 WorkflowState（PaperMetadata/PaperAnalysis）转为 API 响应模型。"""
    papers = [PaperResponse.model_validate(p.model_dump()) for p in state.papers]
    analyses = [
        AnalysisResponse.model_validate(a.model_dump()) if a is not None else None
        for a in state.analyses
    ]
    return RunResponse(
        logs=state.messages,
        papers=papers,
        analyses=analyses,
        qa_answer=state.qa_answer,
        output_excel_path=state.output_excel_path,
        bibtex_path=_find_bibtex_path(),
    )


def _find_bibtex_path() -> Optional[str]:
    path = Path("data") / "papers.bib"
    if path.exists():
        return str(path.resolve())
    return None


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.post("/run", response_model=RunResponse)
def run_workflow(payload: RunRequest) -> RunResponse:
    workflow = build_paper_agent_workflow()

    try:
        initial_state = WorkflowState(
            topic=payload.topic,
            user_goal=payload.user_goal,
            mode="",
            question=payload.question,
            output_language=payload.output_language,
            output_depth=payload.output_depth,
            citation_style=payload.citation_style,
            output_format=payload.output_format,
        )

        result = workflow.invoke(initial_state.model_dump())
        final_state = WorkflowState.model_validate(result)

        return _workflow_state_to_run_response(final_state)
    except Exception as exc:
        logger.exception("Workflow execution failed")
        raise HTTPException(
            status_code=500,
            detail=f"Workflow execution failed: {str(exc)}"
        ) from exc


@router.get("/download/excel")
def download_excel(path: str):
    file_path = Path(path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Excel file not found")
    return FileResponse(
        path=file_path,
        filename=file_path.name,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@router.get("/download/bibtex")
def download_bibtex(path: str):
    file_path = Path(path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="BibTeX file not found")
    return FileResponse(
        path=file_path,
        filename=file_path.name,
        media_type="text/plain",
    )