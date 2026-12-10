"""Executive-grade, role-tailored PDF export for the portfolio."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from fpdf import FPDF

from app.config import settings
from app.models import CatalogItem, ProfileData


PAGE_WIDTH = 210
PAGE_HEIGHT = 297
LEFT_MARGIN = 17
RIGHT_MARGIN = 17
TOP_MARGIN = 16
BOTTOM_MARGIN = 16
CONTENT_WIDTH = PAGE_WIDTH - LEFT_MARGIN - RIGHT_MARGIN

COLORS = {
    "background": (10, 15, 23),
    "panel": (19, 26, 38),
    "panel_alt": (24, 33, 48),
    "white": (245, 248, 250),
    "muted": (184, 196, 209),
    "dim": (137, 151, 168),
    "gold": (245, 158, 11),
    "cyan": (56, 189, 248),
    "cyan_soft": (125, 211, 252),
    "border": (51, 65, 85),
}

_UNICODE_REPLACEMENTS = {
    "\u2013": "-",
    "\u2014": "-",
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2022": "-",
    "\u2026": "...",
    "\u2190": "<-",
    "\u2192": "->",
    "\u2194": "<->",
    "\u00a0": " ",
}
_MARKDOWN_PATTERN = re.compile(r"(\*\*|__|`|#{1,6}\s)")
_SENTENCE_PATTERN = re.compile(r"(?<=[.!?])\s+")


class _ExecutivePDF(FPDF):
    def header(self) -> None:
        self.set_fill_color(*COLORS["background"])
        self.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, style="F")

    def footer(self) -> None:
        self.set_y(-10)
        self.set_draw_color(*COLORS["border"])
        self.line(LEFT_MARGIN, self.get_y(), PAGE_WIDTH - RIGHT_MARGIN, self.get_y())
        self.set_text_color(*COLORS["dim"])
        self.set_font("Helvetica", "", 7)
        self.cell(
            0,
            5,
            _sanitize_pdf_text(
                f"MAINAK SEN | EXECUTIVE CANDIDATE DOSSIER | {self.page_no()}"
            ),
            align="R",
        )


def _sanitize_pdf_text(value: str) -> str:
    """Normalize portfolio text to stable, core-font-safe ASCII."""
    text = str(value)
    for source, replacement in _UNICODE_REPLACEMENTS.items():
        text = text.replace(source, replacement)
    text = _MARKDOWN_PATTERN.sub("", text)
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    return " ".join(text.split())


def _slug(value: str) -> str:
    normalized = _sanitize_pdf_text(value).lower()
    normalized = re.sub(r"[^a-z0-9]+", "-", normalized).strip("-")
    return normalized[:48]


def tailored_pdf_filename(role_title: str = "", company_name: str = "") -> str:
    """Build a distinct, filesystem-safe filename for the requested brief."""
    parts = [
        part
        for part in (_slug(role_title), _slug(company_name))
        if part
    ]
    suffix = "_".join(parts)
    return (
        f"Mainak_Sen_{suffix}_Brief.pdf"
        if suffix
        else "Mainak_Sen_Tailored_Brief.pdf"
    )


def _set_font(
    pdf: FPDF,
    *,
    size: float,
    bold: bool = False,
    color: tuple[int, int, int] | None = None,
) -> None:
    pdf.set_font("Helvetica", "B" if bold else "", size)
    if color is not None:
        pdf.set_text_color(*color)


def _write_wrapped(
    pdf: FPDF,
    text: str,
    *,
    size: float,
    color: tuple[int, int, int],
    line_height: float,
    indent: float = 0,
) -> float:
    pdf.set_x(LEFT_MARGIN + indent)
    _set_font(pdf, size=size, color=color)
    width = CONTENT_WIDTH - indent
    pdf.multi_cell(width, line_height, _sanitize_pdf_text(text))
    return pdf.get_y()


def _section_title(pdf: FPDF, title: str) -> None:
    pdf.ln(3)
    _set_font(pdf, size=11, bold=True, color=COLORS["cyan"])
    pdf.cell(0, 6, _sanitize_pdf_text(title), ln=1)
    pdf.set_draw_color(*COLORS["border"])
    pdf.line(LEFT_MARGIN, pdf.get_y(), PAGE_WIDTH - RIGHT_MARGIN, pdf.get_y())
    pdf.ln(2)


def _ensure_space(pdf: FPDF, needed: float) -> None:
    if pdf.get_y() + needed > PAGE_HEIGHT - BOTTOM_MARGIN:
        pdf.add_page()


def _line_count(pdf: FPDF, text: str, width: float) -> int:
    count = 0
    for paragraph in _sanitize_pdf_text(text).split("\n"):
        words = paragraph.split()
        if not words:
            count += 1
            continue
        current = words[0]
        for word in words[1:]:
            candidate = f"{current} {word}"
            if pdf.get_string_width(candidate) <= width:
                current = candidate
            else:
                count += 1
                current = word
        count += 1
    return count


def _bullet_list(
    pdf: FPDF,
    bullets: list[str],
    *,
    size: float = 9,
    color: tuple[int, int, int] = COLORS["muted"],
) -> None:
    for bullet in bullets:
        clean = _sanitize_pdf_text(bullet)
        if not clean:
            continue
        _ensure_space(pdf, 12)
        pdf.set_x(LEFT_MARGIN)
        _set_font(pdf, size=size, bold=True, color=COLORS["gold"])
        pdf.cell(5, size * 0.48, "-", align="L")
        pdf.set_x(LEFT_MARGIN + 5)
        _set_font(pdf, size=size, color=color)
        pdf.multi_cell(CONTENT_WIDTH - 5, size * 0.48, clean)


def _draw_pill_row(
    pdf: FPDF,
    tags: list[str],
    *,
    size: float = 7.5,
) -> None:
    if not tags:
        return
    _set_font(pdf, size=size, bold=True, color=COLORS["cyan_soft"])
    x = LEFT_MARGIN
    y = pdf.get_y()
    gap = 2
    line_height = 5.5
    for tag in tags:
        clean = _sanitize_pdf_text(tag)
        if not clean:
            continue
        width = min(pdf.get_string_width(clean) + 5, CONTENT_WIDTH)
        if x + width > PAGE_WIDTH - RIGHT_MARGIN:
            x = LEFT_MARGIN
            y += line_height + 2
        _ensure_space(pdf, line_height + 2)
        if y + line_height > PAGE_HEIGHT - BOTTOM_MARGIN:
            pdf.add_page()
            y = pdf.get_y()
        pdf.set_fill_color(*COLORS["panel_alt"])
        pdf.set_draw_color(*COLORS["border"])
        pdf.rect(x, y, width, line_height, style="FD")
        pdf.set_xy(x, y)
        pdf.cell(width, line_height, clean, align="C")
        x += width + gap
    pdf.set_y(y + line_height + 2)


def _role_keywords(role_title: str) -> set[str]:
    role = role_title.lower()
    keywords: set[str] = set()
    if any(word in role for word in ("rag", "genai", "llm", "agent", "ai")):
        keywords.update(
            ("rag", "llm", "agent", "guardrail", "chroma", "langchain", "mcp")
        )
    if any(word in role for word in ("backend", "systems", "full-stack", "software")):
        keywords.update(
            ("fastapi", "sql", "postgres", "spring", "laravel", "full-stack", "api")
        )
    if any(word in role for word in ("ml", "machine learning", "data")):
        keywords.update(("ml", "machine learning", "nlp", "tf-idf", "classification"))
    if any(word in role for word in ("product", "founder")):
        keywords.update(("product", "full-stack", "app", "system", "delivery"))
    return keywords


def _rank_items(
    selected_items: list[CatalogItem],
    role_title: str,
    custom_note: str,
) -> list[CatalogItem]:
    role_terms = _role_keywords(role_title)
    note_terms = {
        word.lower()
        for word in re.findall(r"[a-zA-Z][a-zA-Z0-9-]+", custom_note)
        if len(word) >= 4
    }

    def score(item: CatalogItem) -> int:
        haystack = " ".join(
            (
                item.title,
                item.summary,
                item.subtitle,
                " ".join(item.domain_tags),
                " ".join(item.tech_stack),
                " ".join(item.highlights),
            )
        ).lower()
        return sum(4 for term in role_terms if term in haystack) + sum(
            2 for term in note_terms if term in haystack
        )

    return sorted(selected_items, key=score, reverse=True)


def _tailored_fit_bullets(
    role_title: str,
    company_name: str,
    custom_note: str,
    selected_items: list[CatalogItem],
    ai_summary: str,
) -> list[str]:
    role = role_title.strip() or "target engineering role"
    company = company_name.strip()
    bullets: list[str] = []

    if ai_summary.strip():
        sentences = [
            sentence.strip()
            for sentence in _SENTENCE_PATTERN.split(ai_summary.strip())
            if sentence.strip()
        ]
        bullets.extend(
            f"Fit pitch: {sentence}" for sentence in sentences[:3]
        )

    if company:
        bullets.append(
            f"Company fit: Mainak can connect his grounded AI and systems work "
            f"to {company} for the {role} priorities."
        )
    else:
        bullets.append(
            f"Role fit: Mainak's RAG, agentic, ML, and full-stack execution "
            f"maps directly to the {role} scope."
        )

    evidence = ", ".join(item.title for item in selected_items[:3])
    if evidence:
        bullets.append(f"Selected evidence: {evidence}.")

    if custom_note.strip():
        bullets.append(f"Requested emphasis: {custom_note.strip()}")

    return bullets


def _deduplicate_highlights(item: CatalogItem) -> list[str]:
    seen: set[str] = set()
    deduplicated: list[str] = []
    for line in item.highlights:
        normalized = re.sub(r"\s+", " ", _sanitize_pdf_text(line)).lower()
        if normalized and normalized not in seen:
            seen.add(normalized)
            deduplicated.append(line)
    summary = re.sub(r"\s+", " ", _sanitize_pdf_text(item.summary)).lower()
    return [
        line
        for line in deduplicated
        if re.sub(r"\s+", " ", _sanitize_pdf_text(line)).lower() != summary
    ]


def _draw_item_card(
    pdf: FPDF,
    item: CatalogItem,
    index: int,
) -> None:
    title = _sanitize_pdf_text(item.title)
    subtitle = _sanitize_pdf_text(item.subtitle)
    summary = _sanitize_pdf_text(item.summary)
    highlights = _deduplicate_highlights(item)
    stack = [_sanitize_pdf_text(tag) for tag in item.tech_stack if tag]

    _set_font(pdf, size=11, bold=True, color=COLORS["white"])
    title_lines = _line_count(pdf, title, CONTENT_WIDTH - 13)
    subtitle_lines = _line_count(pdf, subtitle, CONTENT_WIDTH - 13)
    summary_lines = _line_count(pdf, summary, CONTENT_WIDTH - 13)
    highlight_lines = sum(
        _line_count(pdf, line, CONTENT_WIDTH - 18) for line in highlights
    )
    estimated = (
        12
        + title_lines * 5.2
        + subtitle_lines * 4.2
        + summary_lines * 4.4
        + highlight_lines * 4.2
        + (len(stack) > 0) * 12
    )
    _ensure_space(pdf, min(estimated, 95))

    card_y = pdf.get_y()
    card_height = max(estimated, 30)
    pdf.set_fill_color(*COLORS["panel"])
    pdf.set_draw_color(*COLORS["border"])
    pdf.rect(
        LEFT_MARGIN,
        card_y,
        CONTENT_WIDTH,
        card_height,
        style="FD",
    )
    pdf.set_y(card_y + 4)

    pdf.set_x(LEFT_MARGIN + 4)
    _set_font(pdf, size=8, bold=True, color=COLORS["gold"])
    pdf.cell(9, 5, f"{index:02d}", align="L")
    pdf.set_x(LEFT_MARGIN + 13)
    _set_font(pdf, size=11, bold=True, color=COLORS["white"])
    pdf.multi_cell(CONTENT_WIDTH - 17, 5.2, title)

    pdf.set_x(LEFT_MARGIN + 13)
    _set_font(pdf, size=8.5, color=COLORS["cyan_soft"])
    pdf.multi_cell(CONTENT_WIDTH - 17, 4.2, subtitle)

    if item.location:
        pdf.set_x(LEFT_MARGIN + 13)
        _set_font(pdf, size=8, color=COLORS["dim"])
        pdf.cell(0, 4.2, _sanitize_pdf_text(item.location), ln=1)

    pdf.set_x(LEFT_MARGIN + 13)
    _write_wrapped(
        pdf,
        summary,
        size=8.8,
        color=COLORS["muted"],
        line_height=4.4,
        indent=13,
    )

    for highlight in highlights[:4]:
        pdf.set_x(LEFT_MARGIN + 13)
        _set_font(pdf, size=8.5, bold=True, color=COLORS["gold"])
        pdf.cell(4, 4.2, "-", align="L")
        pdf.set_x(LEFT_MARGIN + 17)
        _set_font(pdf, size=8.5, color=COLORS["muted"])
        pdf.multi_cell(CONTENT_WIDTH - 17, 4.2, _sanitize_pdf_text(highlight))

    if stack:
        pdf.set_x(LEFT_MARGIN + 13)
        _draw_pill_row(pdf, stack[:10], size=7)

    pdf.ln(4)


def _draw_header(
    pdf: FPDF,
    profile: ProfileData,
    role_title: str,
    company_name: str,
) -> None:
    pdf.set_fill_color(*COLORS["panel"])
    pdf.rect(LEFT_MARGIN, TOP_MARGIN, CONTENT_WIDTH, 64, style="F")
    pdf.set_y(TOP_MARGIN + 8)
    pdf.set_x(LEFT_MARGIN + 6)
    _set_font(pdf, size=24, bold=True, color=COLORS["white"])
    pdf.cell(0, 11, _sanitize_pdf_text(profile.name), ln=1)

    pdf.set_x(LEFT_MARGIN + 6)
    _set_font(pdf, size=10, color=COLORS["gold"])
    pdf.multi_cell(
        CONTENT_WIDTH - 12,
        5,
        _sanitize_pdf_text(
            "AI & Systems Engineer | GenAI, RAG, Agentic AI & Full-Stack Delivery"
        ),
    )

    target = " | ".join(
        part
        for part in (role_title.strip(), company_name.strip())
        if part
    )
    if target:
        pdf.set_x(LEFT_MARGIN + 6)
        _set_font(pdf, size=9, bold=True, color=COLORS["cyan_soft"])
        pdf.multi_cell(CONTENT_WIDTH - 12, 5, _sanitize_pdf_text(f"TARGET  {target}"))

    pdf.set_x(LEFT_MARGIN + 6)
    _set_font(pdf, size=8, color=COLORS["muted"])
    pdf.cell(0, 4.5, _sanitize_pdf_text(profile.email), ln=1)

    pdf.set_x(LEFT_MARGIN + 6)
    _set_font(pdf, size=8, bold=True, color=COLORS["cyan_soft"])
    link_width = 32
    for label, url in (
        ("GitHub", profile.github_url),
        ("LinkedIn", profile.linkedin_url),
        ("Instagram", profile.instagram_url),
    ):
        pdf.cell(link_width, 5, label, link=url)
    pdf.ln(8)


def generate_tailored_pdf(
    profile: ProfileData,
    selected_items: list[CatalogItem],
    role_title: str = "",
    company_name: str = "",
    custom_note: str = "",
    ai_summary: str = "",
) -> Path:
    """Generate a tailored, executive-grade candidate dossier."""
    exports_dir = Path(settings.exports_dir)
    exports_dir.mkdir(parents=True, exist_ok=True)
    output_path = exports_dir / tailored_pdf_filename(role_title, company_name)

    pdf = _ExecutivePDF(orientation="P", unit="mm", format="A4")
    pdf.set_margins(LEFT_MARGIN, TOP_MARGIN, RIGHT_MARGIN)
    pdf.set_auto_page_break(auto=True, margin=BOTTOM_MARGIN)
    pdf.add_page()
    _draw_header(pdf, profile, role_title, company_name)

    ranked_items = _rank_items(selected_items, role_title, custom_note)
    fit_bullets = _tailored_fit_bullets(
        role_title,
        company_name,
        custom_note,
        ranked_items,
        ai_summary,
    )
    _section_title(pdf, "TAILORED ROLE & COMPANY FIT")
    _bullet_list(pdf, fit_bullets)

    _section_title(pdf, "SHORTLISTED BUILDS & IMPACT")
    if ranked_items:
        for index, item in enumerate(ranked_items, start=1):
            _draw_item_card(pdf, item, index)
    else:
        _bullet_list(pdf, ["No shortlisted builds were supplied."])

    _section_title(pdf, "RELEVANT SKILLS & EDUCATION")
    role_terms = _role_keywords(role_title)
    note_terms = {
        word.lower()
        for word in re.findall(r"[a-zA-Z][a-zA-Z0-9-]+", custom_note)
        if len(word) >= 4
    }

    def skill_score(group: tuple[str, list[str]]) -> int:
        text = " ".join((group[0], *group[1])).lower()
        return sum(2 for term in role_terms if term in text) + sum(
            1 for term in note_terms if term in text
        )

    ranked_groups = sorted(
        profile.skills_grouped.items(),
        key=skill_score,
        reverse=True,
    )
    for group_name, skills in ranked_groups:
        _ensure_space(pdf, 22)
        _set_font(pdf, size=9, bold=True, color=COLORS["gold"])
        pdf.multi_cell(CONTENT_WIDTH, 4.8, _sanitize_pdf_text(group_name))
        _write_wrapped(
            pdf,
            ", ".join(skills),
            size=8.5,
            color=COLORS["muted"],
            line_height=4.2,
            indent=3,
        )

    _ensure_space(pdf, 20)
    _set_font(pdf, size=9, bold=True, color=COLORS["gold"])
    pdf.cell(0, 5, "EDUCATION", ln=1)
    _write_wrapped(
        pdf,
        (
            f"B.Tech CSE (AI & ML), SRMIST, graduating {profile.graduation_year}; "
            "CGPA 9.42/10."
        ),
        size=8.5,
        color=COLORS["muted"],
        line_height=4.2,
        indent=3,
    )

    pdf.output(str(output_path))
    return output_path
