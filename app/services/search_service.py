import asyncio
import logging
from typing import List

from app.config import get_settings
from app.services.ranking_service import RankingService
from app.state.schemas import PaperMetadata
from app.tools.search_arxiv import ArxivSearchTool
from app.tools.search_semantic_scholar import SemanticScholarSearchTool

logger = logging.getLogger(__name__)


class SearchService:
    """Unified paper search service."""

    def __init__(self) -> None:
        settings = get_settings()
        self.enable_semantic_scholar = settings.enable_semantic_scholar
        self.arxiv_tool = ArxivSearchTool()
        self.semantic_scholar_tool = SemanticScholarSearchTool(
            api_key=settings.semantic_scholar_api_key
        )
        self.ranking_service = RankingService()

    async def search_papers(self, topic: str, max_results: int = 5) -> List[PaperMetadata]:
        logger.info("Starting unified paper search for topic=%s", topic)

        fetch_size = max_results * 3

        tasks = [self._safe_search_arxiv(topic, fetch_size)]

        if self.enable_semantic_scholar:
            tasks.append(self._safe_search_semantic_scholar(topic, fetch_size))

        results = await asyncio.gather(*tasks)

        arxiv_papers = results[0]
        semantic_papers = results[1] if len(results) > 1 else []

        raw_papers = arxiv_papers + semantic_papers
        deduped_papers = self.ranking_service.deduplicate_by_title(raw_papers)
        ranked_papers = self.ranking_service.rank_papers(topic, deduped_papers)
        final_papers = ranked_papers[:max_results]

        logger.info(
            "Unified search completed. arxiv=%s semantic=%s raw=%s deduped=%s final=%s",
            len(arxiv_papers),
            len(semantic_papers),
            len(raw_papers),
            len(deduped_papers),
            len(final_papers),
        )
        return final_papers

    async def _safe_search_arxiv(self, topic: str, max_results: int) -> List[PaperMetadata]:
        try:
            return await self.arxiv_tool.search(topic=topic, max_results=max_results)
        except Exception as exc:
            logger.exception("arXiv search failed: %s", exc)
            return []

    async def _safe_search_semantic_scholar(self, topic: str, max_results: int) -> List[PaperMetadata]:
        try:
            return await self.semantic_scholar_tool.search(topic=topic, max_results=max_results)
        except Exception as exc:
            logger.exception("Semantic Scholar search failed: %s", exc)
            return []