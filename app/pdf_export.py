"""Tailored, core-font-safe PDF export for the portfolio."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from fpdf import FPDF

from app.config import settings
from app.models import CatalogItem, ProfileData


_UNICODE_REPLACEMENTS = {
    "\u2013": "-",
    "\u2014": "-",
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2022": "*",
    "\u2026": "...",
    "\u2190": "<-",
    "\u2192": "->",
    "\u2194": "<->",
    "\u00a0": " ",
}
_NON_LATIN_PATTERN = re.compile(
    "[^\u0000-\u024f\u1e00-\u1eff\u2000-\u206f\u20a0-\u20cf]"
)


def _sanitize_pdf_text(value: str) -> str:
    """Convert text to clean Latin-1-safe text for FPDF core fonts."""
    text = str(value)
    for source, replacement in _UNICODE_REPLACEMENTS.items():
        text = text.replace(source, replacement)
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = _NON_LATIN_PATTERN.sub("?", text)
    return " ".join(text.split())


def _write_wrapped(
    pdf: FPDF,
    text: str,
    *,
    size: float,
    color: tuple[int, int, int],
    indent: float = 0,
) -> None:
    pdf.set_x(pdf.l_margin + indent)
    pdf.set_font("Helvetica", "", size)
    pdf.set_text_color(*color)
    pdf.multi_cell(
        pdf.w - pdf.l_margin - pdf.r_margin - indent,
        size * 1.45,
        _sanitize_pdf_text(text),
    )


def generate_tailored_pdf(
    profile: ProfileData,
    selected_items: list[CatalogItem],
    role_title: str = "",
    company_name: str = "",
    custom_note: str = "",
    ai_summary: str = "",
) -> Path:
    """Generate a tailored portfolio brief and return its output path."""
    exports_dir = Path(settings.exports_dir)
    exports_dir.mkdir(parents=True, exist_ok=True)
    output_path = exports_dir / "Mainak_Sen_Tailored_Brief.pdf"

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_margins(17, 16, 17)
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    pdf.set_fill_color(20, 28, 36)
    pdf.rect(0, 0, 210, 297, style="F")
    pdf.set_text_color(240, 236, 226)
    pdf.set_font("Helvetica", "B", 24)
    pdf.cell(0, 11, _sanitize_pdf_text(profile.name), ln=1)

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(218, 188, 122)
    pdf.multi_cell(
        pdf.w - pdf.l_margin - pdf.r_margin,
        5,
        _sanitize_pdf_text(profile.headline),
    )
    pdf.set_text_color(210, 218, 222)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(
        0,
        5,
        _sanitize_pdf_text(
            f"{profile.email} | {profile.phone} | {profile.location}"
        ),
        ln=1,
    )
    pdf.cell(
        0,
        5,
        _sanitize_pdf_text(
            f"{profile.github_url} | {profile.linkedin_url} | "
            f"{profile.instagram_url}"
        ),
        ln=1,
    )

    target_parts = [
        part
        for part in (role_title.strip(), company_name.strip())
        if part
    ]
    if target_parts:
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(86, 210, 177)
        pdf.cell(
            0,
            7,
            _sanitize_pdf_text("TARGET  " + " | ".join(target_parts)),
            ln=1,
        )

    summary = ai_summary.strip() or custom_note.strip()
    if summary:
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(218, 188, 122)
        pdf.cell(0, 6, "TAILORED FIT", ln=1)
        _write_wrapped(
            pdf,
            summary,
            size=9.5,
            color=(225, 230, 232),
        )

    if custom_note.strip() and ai_summary.strip():
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(218, 188, 122)
        pdf.cell(0, 6, "NOTE", ln=1)
        _write_wrapped(
            pdf,
            custom_note,
            size=9.5,
            color=(225, 230, 232),
        )

    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(86, 210, 177)
    pdf.cell(0, 7, "SHORTLISTED DOMAIN WORK", ln=1)

    for item in selected_items:
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(240, 236, 226)
        pdf.multi_cell(
            pdf.w - pdf.l_margin - pdf.r_margin,
            6,
            _sanitize_pdf_text(item.title),
        )
        pdf.set_font("Helvetica", "", 8.5)
        pdf.set_text_color(218, 188, 122)
        pdf.multi_cell(
            pdf.w - pdf.l_margin - pdf.r_margin,
            4.8,
            _sanitize_pdf_text(item.subtitle),
        )
        if item.location:
            pdf.set_text_color(170, 182, 188)
            pdf.cell(0, 5, _sanitize_pdf_text(item.location), ln=1)

        _write_wrapped(
            pdf,
            item.summary,
            size=9,
            color=(218, 224, 226),
        )
        for highlight in item.highlights:
            pdf.set_x(pdf.l_margin + 2)
            pdf.set_font("Helvetica", "", 8.8)
            pdf.set_text_color(210, 218, 222)
            pdf.multi_cell(
                pdf.w - pdf.l_margin - pdf.r_margin - 2,
                4.8,
                _sanitize_pdf_text("- " + highlight),
            )
        if item.tech_stack:
            pdf.set_x(pdf.l_margin)
            pdf.set_font("Helvetica", "B", 8.5)
            pdf.set_text_color(86, 210, 177)
            pdf.multi_cell(
                pdf.w - pdf.l_margin - pdf.r_margin,
                5,
                _sanitize_pdf_text("STACK  " + " | ".join(item.tech_stack)),
            )

    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(86, 210, 177)
    pdf.cell(0, 7, "SKILLS & EDUCATION", ln=1)

    for group_name, skills in profile.skills_grouped.items():
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(218, 188, 122)
        pdf.cell(0, 5, _sanitize_pdf_text(group_name), ln=1)
        _write_wrapped(
            pdf,
            ", ".join(skills),
            size=8.8,
            color=(210, 218, 222),
            indent=2,
        )

    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(218, 188, 122)
    pdf.cell(0, 5, "EDUCATION", ln=1)
    _write_wrapped(
        pdf,
        (
            f"B.Tech CSE (AI & ML), SRMIST, "
            f"graduating {profile.graduation_year}"
        ),
        size=8.8,
        color=(210, 218, 222),
        indent=2,
    )

    pdf.output(str(output_path))
    return output_path
