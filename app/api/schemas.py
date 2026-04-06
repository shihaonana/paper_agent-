from typing import Any, List, Optional

from pydantic import BaseModel, Field


class RunRequest(BaseModel):
    topic: str = Field(..., description="Research topic")
    user_goal: Optional[str] = Field(default=None, description="Natural language goal")
    question: Optional[str] = Field(default=None, description="Optional writing/research question")

    output_language: str = Field(default="zh", description="zh or en")
    output_depth: str = Field(default="standard", description="brief/standard/deep")
    citation_style: str = Field(default="author_year", description="author_year or numeric")
    output_format: str = Field(default="markdown", description="markdown or plain_text")


class AuthorResponse(BaseModel):
    name: str
    affiliation: Optional[str] = None


class PaperResponse(BaseModel):
    title: str
    abstract: Optional[str] = None
    authors: List[AuthorResponse] = []
    year: Optional[int] = None
    venue: Optional[str] = None
    doi: Optional[str] = None
    url: Optional[str] = None
    pdf_url: Optional[str] = None
    citation_count: Optional[int] = None
    source: Optional[str] = None
    quartile_or_rank: Optional[str] = None
    relevance_score: Optional[float] = None
    local_pdf_path: Optional[str] = None
    parsed_text: Optional[str] = None
    cluster_label: Optional[int] = None


class AnalysisResponse(BaseModel):
    title: str
    quartile_or_rank: Optional[str] = None
    authors: List[str] = []
    citation_format: Optional[str] = None
    citation_apa: Optional[str] = None
    citation_ieee: Optional[str] = None
    citation_gbt: Optional[str] = None
    bibtex_key: Optional[str] = None
    in_text_citation: Optional[str] = None
    problem_statement: Optional[str] = None
    solution_method: Optional[str] = None
    innovation_points: List[str] = []
    experiment_methods: List[str] = []
    datasets: List[str] = []
    results: Optional[str] = None
    limitations: Optional[str] = None
    ai_score: Optional[float] = None
    ai_comment: Optional[str] = None


class RunResponse(BaseModel):
    logs: List[str] = []
    papers: List[PaperResponse] = []
    analyses: List[Optional[AnalysisResponse]] = []
    qa_answer: Optional[str] = None
    output_excel_path: Optional[str] = None
    bibtex_path: Optional[str] = None