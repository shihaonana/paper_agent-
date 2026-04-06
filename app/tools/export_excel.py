import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

from app.state.schemas import PaperAnalysis, PaperMetadata

logger = logging.getLogger(__name__)


class ExcelExportTool:
    """Export searched and analyzed papers to an Excel file."""

    def export(
        self,
        papers: List[PaperMetadata],
        analyses: List[Optional[PaperAnalysis]],
        output_path: Path,
    ) -> Path:
        rows = []

        for idx, paper in enumerate(papers):
            analysis = analyses[idx] if idx < len(analyses) else None

            row = {
                "title": paper.title,
                "authors": ", ".join([author.name for author in paper.authors]) if paper.authors else "",
                "year": paper.year,
                "venue": paper.venue,
                "source": paper.source,
                "doi": paper.doi,
                "url": paper.url,
                "pdf_url": paper.pdf_url,
                "citation_count": paper.citation_count,
                "quartile_or_rank": paper.quartile_or_rank,
                "relevance_score": paper.relevance_score,
                "citation_format": analysis.citation_format if analysis else None,
                "citation_apa": analysis.citation_apa if analysis else None,
                "citation_ieee": analysis.citation_ieee if analysis else None,
                "citation_gbt": analysis.citation_gbt if analysis else None,
                "problem_statement": analysis.problem_statement if analysis else None,
                "solution_method": analysis.solution_method if analysis else None,
                "innovation_points": self._join_list(analysis.innovation_points if analysis else []),
                "experiment_methods": self._join_list(analysis.experiment_methods if analysis else []),
                "datasets": self._join_list(analysis.datasets if analysis else []),
                "results": analysis.results if analysis else None,
                "limitations": analysis.limitations if analysis else None,
                "ai_score": analysis.ai_score if analysis else None,
                "ai_comment": analysis.ai_comment if analysis else None,
            }
            rows.append(row)

        df = pd.DataFrame(rows)

        columns_map = {
            "title": "论文标题",
            "authors": "作者",
            "year": "年份",
            "venue": "期刊/会议",
            "source": "来源",
            "doi": "DOI",
            "url": "链接",
            "pdf_url": "PDF 链接",
            "citation_count": "引用数",
            "quartile_or_rank": "排名/分区",
            "relevance_score": "相关性分数",
            "citation_format": "引用格式",
            "citation_apa": "APA 引用",
            "citation_ieee": "IEEE 引用",
            "citation_gbt": "GB/T 引用",
            "problem_statement": "问题",
            "solution_method": "方法",
            "innovation_points": "创新点",
            "experiment_methods": "实验手段",
            "datasets": "数据集",
            "results": "实验结果",
            "limitations": "局限性",
            "ai_score": "AI评分",
            "ai_comment": "AI评价",
        }
        df.rename(columns=columns_map, inplace=True)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        final_output_path = self._safe_output_path(output_path)

        df.to_excel(final_output_path, index=False)
        self._beautify_excel(final_output_path)

        logger.info("Excel exported successfully: %s", final_output_path)
        return final_output_path

    def _safe_output_path(self, output_path: Path) -> Path:
        """If target file is locked/opened, export to a timestamped filename instead."""
        if not output_path.exists():
            return output_path

        try:
            with open(output_path, "ab"):
                return output_path
        except PermissionError:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            new_name = f"{output_path.stem}_{timestamp}{output_path.suffix}"
            fallback_path = output_path.with_name(new_name)
            logger.warning("Target Excel file is locked, fallback to: %s", fallback_path)
            return fallback_path

    def _beautify_excel(self, output_path: Path) -> None:
        workbook = load_workbook(output_path)
        sheet = workbook.active

        sheet.freeze_panes = "A2"

        for cell in sheet[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)

        for column_cells in sheet.columns:
            max_length = 0
            column_letter = get_column_letter(column_cells[0].column)

            for cell in column_cells:
                cell_value = "" if cell.value is None else str(cell.value)
                if len(cell_value) > max_length:
                    max_length = len(cell_value)

            adjusted_width = min(max(max_length + 2, 12), 60)
            sheet.column_dimensions[column_letter].width = adjusted_width

        workbook.save(output_path)

    @staticmethod
    def _join_list(items: List[str]) -> str:
        if not items:
            return ""
        return " | ".join(items)