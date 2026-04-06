from typing import List, Optional

from pydantic import BaseModel, Field


class Author(BaseModel):
    name: str = Field(..., description="Author full name")
    affiliation: Optional[str] = Field(default=None, description="Author affiliation if available")


class PaperMetadata(BaseModel):
    title: str = Field(..., description="Paper title")
    abstract: Optional[str] = Field(default=None, description="Paper abstract")
    authors: List[Author] = Field(default_factory=list, description="Paper authors")
    year: Optional[int] = Field(default=None, description="Publication year")
    venue: Optional[str] = Field(default=None, description="Journal or conference")
    doi: Optional[str] = Field(default=None, description="DOI")
    url: Optional[str] = Field(default=None, description="Paper URL")
    pdf_url: Optional[str] = Field(default=None, description="Paper PDF URL")
    citation_count: Optional[int] = Field(default=None, description="Citation count")
    source: Optional[str] = Field(default=None, description="Data source")
    quartile_or_rank: Optional[str] = Field(default=None, description="JCR/CCF/other rank if available")
    relevance_score: Optional[float] = Field(default=None, description="Simple relevance score for ranking")
    local_pdf_path: Optional[str] = Field(default=None, description="Downloaded local PDF path")
    parsed_text: Optional[str] = Field(default=None, description="Extracted text from PDF")
    cluster_label: Optional[int] = Field(default=None, description="Cluster label")


class PaperAnalysis(BaseModel):
    title: str
    quartile_or_rank: Optional[str] = None
    authors: List[str] = Field(default_factory=list)
    citation_format: Optional[str] = None
    citation_apa: Optional[str] = None
    citation_ieee: Optional[str] = None
    citation_gbt: Optional[str] = None
    bibtex_key: Optional[str] = None
    in_text_citation: Optional[str] = None
    problem_statement: Optional[str] = None
    solution_method: Optional[str] = None
    innovation_points: List[str] = Field(default_factory=list)
    experiment_methods: List[str] = Field(default_factory=list)
    datasets: List[str] = Field(default_factory=list)
    results: Optional[str] = None
    limitations: Optional[str] = None
    ai_score: Optional[float] = None
    ai_comment: Optional[str] = None


class WorkflowState(BaseModel):
    topic: str
    user_goal: Optional[str] = None
    mode: str = "qa"
    question: Optional[str] = None

    output_language: str = "zh"
    output_depth: str = "standard"
    citation_style: str = "author_year"
    output_format: str = "markdown"

    papers: List[PaperMetadata] = Field(default_factory=list)
    analyses: List[Optional[PaperAnalysis]] = Field(default_factory=list)
    output_excel_path: Optional[str] = None
    qa_answer: Optional[str] = None
    is_terminated: bool = False
    messages: List[str] = Field(default_factory=list)