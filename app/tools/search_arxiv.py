import logging
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional
from urllib.parse import urlencode

import httpx

from app.state.schemas import Author, PaperMetadata

logger = logging.getLogger(__name__)

ARXIV_API_URL = "https://export.arxiv.org/api/query"


class ArxivSearchTool:
    """Search papers from arXiv API and convert them into PaperMetadata objects."""

    def __init__(self, timeout: float = 20.0) -> None:
        self.timeout = timeout

    async def search(self, topic: str, max_results: int = 10) -> List[PaperMetadata]:
        query = self._build_query(topic)

        params = {
            "search_query": query,
            "start": 0,
            "max_results": max_results,
            "sortBy": "relevance",
            "sortOrder": "descending",
        }
        url = f"{ARXIV_API_URL}?{urlencode(params)}"
        logger.info("Searching arXiv with query=%s", query)

        async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
            response = await client.get(url)
            response.raise_for_status()

        return self._parse_response(response.text)

    def _build_query(self, topic: str) -> str:
        cleaned = " ".join(topic.strip().split())
        if not cleaned:
            return "all:agent"

        # 第一版策略：优先在 title 和 abstract 中搜主题
        return f'ti:"{cleaned}" OR abs:"{cleaned}" OR all:"{cleaned}"'

    def _parse_response(self, xml_text: str) -> List[PaperMetadata]:
        ns = {
            "atom": "http://www.w3.org/2005/Atom",
            "arxiv": "http://arxiv.org/schemas/atom",
        }

        root = ET.fromstring(xml_text)
        entries = root.findall("atom:entry", ns)

        papers: List[PaperMetadata] = []

        for entry in entries:
            title = self._get_text(entry, "atom:title", ns)
            abstract = self._get_text(entry, "atom:summary", ns)

            authors = []
            for author_elem in entry.findall("atom:author", ns):
                name = self._get_text(author_elem, "atom:name", ns)
                if name:
                    authors.append(Author(name=name))

            published = self._get_text(entry, "atom:published", ns)
            year = None
            if published and len(published) >= 4:
                try:
                    year = int(published[:4])
                except ValueError:
                    year = None

            entry_id = self._get_text(entry, "atom:id", ns)

            pdf_url = None
            for link in entry.findall("atom:link", ns):
                title_attr = link.attrib.get("title")
                href = link.attrib.get("href")
                if title_attr == "pdf" and href:
                    pdf_url = href
                    break

            paper = PaperMetadata(
                title=title.strip() if title else "Unknown Title",
                abstract=abstract.strip() if abstract else None,
                authors=authors,
                year=year,
                venue="arXiv",
                doi=None,
                url=entry_id,
                pdf_url=pdf_url,
                citation_count=None,
                source="arXiv",
                quartile_or_rank=None,
                relevance_score=None,
            )
            papers.append(paper)

        logger.info("Parsed %s papers from arXiv response", len(papers))
        return papers

    @staticmethod
    def _get_text(element: ET.Element, path: str, ns: Dict[str, str]) -> Optional[str]:
        target = element.find(path, ns)
        if target is not None and target.text:
            return target.text.strip()
        return None