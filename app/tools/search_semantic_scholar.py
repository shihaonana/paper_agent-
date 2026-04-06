import asyncio
import logging
from typing import List, Optional

import httpx

from app.state.schemas import Author, PaperMetadata

logger = logging.getLogger(__name__)

SEMANTIC_SCHOLAR_API_URL = "https://api.semanticscholar.org/graph/v1/paper/search"


class SemanticScholarSearchTool:
    """Search papers from Semantic Scholar API and convert them into PaperMetadata objects."""

    def __init__(self, api_key: Optional[str] = None, timeout: float = 20.0) -> None:
        self.api_key = api_key
        self.timeout = timeout

    async def search(self, topic: str, max_results: int = 10) -> List[PaperMetadata]:
        headers = {}
        if self.api_key:
            headers["x-api-key"] = self.api_key

        limit = min(max_results, 10)

        params = {
            "query": topic,
            "limit": limit,
            "fields": ",".join([
                "title",
                "abstract",
                "year",
                "venue",
                "url",
                "authors",
                "citationCount",
                "externalIds",
                "openAccessPdf",
            ])
        }

        logger.info("Searching Semantic Scholar for topic=%s max_results=%s", topic, limit)

        async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
            for attempt in range(3):
                response = await client.get(
                    SEMANTIC_SCHOLAR_API_URL,
                    params=params,
                    headers=headers,
                )

                if response.status_code == 429:
                    wait_seconds = 2 * (attempt + 1)
                    logger.warning(
                        "Semantic Scholar rate limited. attempt=%s wait=%ss",
                        attempt + 1,
                        wait_seconds,
                    )
                    await asyncio.sleep(wait_seconds)
                    continue

                response.raise_for_status()
                payload = response.json()
                return self._parse_payload(payload)

        logger.warning("Semantic Scholar rate limit persisted, returning empty result.")
        return []

    def _parse_payload(self, payload) -> List[PaperMetadata]:
        data = payload.get("data", [])
        papers = []

        for item in data:
            authors = []
            for author_item in item.get("authors", []):
                name = author_item.get("name")
                if name:
                    authors.append(Author(name=name))

            external_ids = item.get("externalIds", {}) or {}
            doi = external_ids.get("DOI")

            open_access_pdf = item.get("openAccessPdf") or {}
            pdf_url = open_access_pdf.get("url")

            paper = PaperMetadata(
                title=item.get("title") or "Unknown Title",
                abstract=item.get("abstract"),
                authors=authors,
                year=item.get("year"),
                venue=item.get("venue"),
                doi=doi,
                url=item.get("url"),
                pdf_url=pdf_url,
                citation_count=item.get("citationCount"),
                source="Semantic Scholar",
                quartile_or_rank=None,
                relevance_score=None,
            )
            papers.append(paper)

        logger.info("Parsed %s papers from Semantic Scholar response", len(papers))
        return papers