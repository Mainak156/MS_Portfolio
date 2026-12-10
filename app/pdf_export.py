"""Clean, single-column, role-tailored PDF export."""

from __future__ import annotations

import html
import re
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

from app.config import settings
from app.models import CatalogItem, ProfileData


CHARCOAL = HexColor("#111827")
BODY_TEXT = HexColor("#374151")
DIVIDER = HexColor("#E5E7EB")
MUTED = HexColor("#6B7280")

_MARKDOWN_PATTERN = re.compile(r"(\*\*|__|`|#{1,6}\s)")
_SENTENCE_PATTERN = re.compile(r"(?<=[.!?])\s+")
_LOW_VALUE_SUMMARY = re.compile(
    r"^(public github repository|github repository)",
    re.IGNORECASE,
)
_LOW_VALUE_HIGHLIGHT = re.compile(
    r"^(github stars:\s*0|public github repository|"
    r"github repository .* inspect the source)",
    re.IGNORECASE,
)


def _clean_text(value: str) -> str:
    text = str(value)
    for source, replacement in (
        ("\u2013", "-"),
        ("\u2014", "-"),
        ("\u2018", "'"),
        ("\u2019", "'"),
        ("\u201c", '"'),
        ("\u201d", '"'),
        ("\u2022", "-"),
        ("\u2026", "..."),
        ("\u00a0", " "),
    ):
        text = text.replace(source, replacement)
    text = _MARKDOWN_PATTERN.sub("", text)
    return " ".join(text.split())


def _paragraph_text(value: str) -> str:
    return html.escape(_clean_text(value), quote=False)


def _slug(value: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "-", _clean_text(value).lower())
    return normalized.strip("-")[:48]


def tailored_pdf_filename(role_title: str = "", company_name: str = "") -> str:
    """Create a role/company-specific, filesystem-safe filename."""
    parts = [part for part in (_slug(role_title), _slug(company_name)) if part]
    suffix = "_".join(parts)
    return (
        f"Mainak_Sen_{suffix}_Brief.pdf"
        if suffix
        else "Mainak_Sen_Tailored_Brief.pdf"
    )


def _styles() -> dict[str, ParagraphStyle]:
    sheet = getSampleStyleSheet()
    common = {
        "alignment": TA_LEFT,
        "wordWrap": "LTR",
        "splitLongWords": False,
    }
    return {
        "name": ParagraphStyle(
            "Name",
            parent=sheet["Normal"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=CHARCOAL,
            spaceAfter=5,
            **common,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle",
            parent=sheet["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=15,
            textColor=CHARCOAL,
            spaceAfter=3,
            **common,
        ),
        "target": ParagraphStyle(
            "Target",
            parent=sheet["Normal"],
            fontSize=10.5,
            leading=14.5,
            textColor=BODY_TEXT,
            spaceAfter=5,
            **common,
        ),
        "section": ParagraphStyle(
            "Section",
            parent=sheet["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            textColor=CHARCOAL,
            borderWidth=1,
            borderColor=DIVIDER,
            borderPadding=(0, 0, 5, 0),
            spaceBefore=16,
            spaceAfter=8,
            keepWithNext=True,
            **common,
        ),
        "item_title": ParagraphStyle(
            "ItemTitle",
            parent=sheet["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=10.5,
            leading=14,
            textColor=CHARCOAL,
            spaceBefore=10,
            spaceAfter=3,
            keepWithNext=True,
            **common,
        ),
        "item_meta": ParagraphStyle(
            "ItemMeta",
            parent=sheet["Normal"],
            fontSize=9.5,
            leading=13,
            textColor=MUTED,
            spaceAfter=4,
            **common,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=sheet["Normal"],
            fontSize=10,
            leading=14.5,
            textColor=BODY_TEXT,
            spaceAfter=5,
            **common,
        ),
        "bullet": ParagraphStyle(
            "Bullet",
            parent=sheet["Normal"],
            fontSize=10,
            leading=14.5,
            textColor=BODY_TEXT,
            leftIndent=16,
            firstLineIndent=-10,
            bulletIndent=0,
            spaceAfter=3,
            **common,
        ),
        "stack": ParagraphStyle(
            "Stack",
            parent=sheet["Normal"],
            fontSize=9.5,
            leading=13.5,
            textColor=BODY_TEXT,
            spaceBefore=3,
            spaceAfter=7,
            **common,
        ),
        "skill": ParagraphStyle(
            "Skill",
            parent=sheet["Normal"],
            fontSize=10,
            leading=14.5,
            textColor=BODY_TEXT,
            spaceAfter=5,
            **common,
        ),
    }


def _section_heading(styles: dict[str, ParagraphStyle], title: str) -> Paragraph:
    return Paragraph(
        _paragraph_text(title.upper()),
        styles["section"],
    )


def _role_keywords(role_title: str) -> set[str]:
    role = role_title.lower()
    terms: set[str] = set()
    if any(word in role for word in ("rag", "genai", "llm", "agent", "ai")):
        terms.update(("rag", "llm", "agent", "guardrail", "chroma", "langchain", "mcp"))
    if any(word in role for word in ("backend", "systems", "full-stack", "software")):
        terms.update(("fastapi", "sql", "postgres", "spring", "laravel", "api"))
    if any(word in role for word in ("ml", "machine learning", "data")):
        terms.update(("ml", "machine learning", "nlp", "tf-idf", "classification"))
    if any(word in role for word in ("product", "founder")):
        terms.update(("product", "full-stack", "app", "system", "delivery"))
    return terms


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


def _fit_bullets(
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
        for sentence in _SENTENCE_PATTERN.split(ai_summary.strip()):
            if sentence.strip():
                bullets.append(f"Fit pitch: {sentence.strip()}")

    if company:
        bullets.append(
            f"Company fit: Mainak can connect grounded AI and systems execution "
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

    return bullets[:5]


def _clean_item_summary(item: CatalogItem) -> str:
    summary = _clean_text(item.summary)
    if _LOW_VALUE_SUMMARY.match(summary):
        language = item.primary_language or (
            item.tech_stack[0] if item.tech_stack else "software"
        )
        return f"GitHub project in {language}."
    return summary


def _clean_highlights(item: CatalogItem) -> list[str]:
    seen: set[str] = set()
    highlights: list[str] = []
    summary = _clean_text(item.summary).lower()
    for line in item.highlights:
        clean = _clean_text(line)
        normalized = clean.lower()
        if (
            not clean
            or normalized in seen
            or normalized == summary
            or _LOW_VALUE_HIGHLIGHT.match(clean)
        ):
            continue
        seen.add(normalized)
        highlights.append(clean)
    return highlights


def _item_flowables(
    item: CatalogItem,
    index: int,
    styles: dict[str, ParagraphStyle],
) -> list[Paragraph | Spacer]:
    title = f"{index}. {_paragraph_text(item.title)}"
    meta = _paragraph_text(item.subtitle)
    if item.location:
        meta += f" | {_paragraph_text(item.location)}"

    flowables: list[Paragraph | Spacer] = [
        Paragraph(title, styles["item_title"]),
        Paragraph(meta, styles["item_meta"]),
        Paragraph(_paragraph_text(_clean_item_summary(item)), styles["body"]),
    ]

    for highlight in _clean_highlights(item):
        flowables.append(
            Paragraph(
                _paragraph_text(highlight),
                styles["bullet"],
                bulletText="•",
            )
        )

    stack = [tag for tag in item.tech_stack if tag]
    if stack:
        flowables.append(
            Paragraph(
                f"<b>Stack:</b> {_paragraph_text(', '.join(stack))}",
                styles["stack"],
            )
        )
    if item.url:
        flowables.append(
            Paragraph(
                f'<link href="{html.escape(item.url, quote=True)}">'
                f"{_paragraph_text(item.url)}</link>",
                styles["body"],
            )
        )
    flowables.append(Spacer(1, 4))
    return flowables


def _header_footer(canvas, doc: SimpleDocTemplate) -> None:
    canvas.saveState()
    canvas.setFillColor(HexColor("#FFFFFF"))
    canvas.rect(0, 0, A4[0], A4[1], fill=1, stroke=0)
    canvas.setStrokeColor(DIVIDER)
    canvas.setLineWidth(0.5)
    canvas.line(
        doc.leftMargin,
        0.55 * inch,
        A4[0] - doc.rightMargin,
        0.55 * inch,
    )
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(
        A4[0] - doc.rightMargin,
        0.36 * inch,
        f"MAINAK SEN | CANDIDATE DOSSIER | {doc.page}",
    )
    canvas.restoreState()


def generate_tailored_pdf(
    profile: ProfileData,
    selected_items: list[CatalogItem],
    role_title: str = "",
    company_name: str = "",
    custom_note: str = "",
    ai_summary: str = "",
) -> Path:
    """Generate a flowing, white-background, single-column candidate dossier."""
    exports_dir = Path(settings.exports_dir)
    exports_dir.mkdir(parents=True, exist_ok=True)
    output_path = exports_dir / tailored_pdf_filename(role_title, company_name)

    styles = _styles()
    document = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=0.7 * inch,
        leftMargin=0.7 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch,
        title="Mainak Sen - Tailored Candidate Dossier",
        author="Mainak Sen",
        allowSplitting=True,
    )

    flowables: list[Paragraph | Spacer | KeepTogether] = [
        Paragraph(_paragraph_text(profile.name), styles["name"]),
        Paragraph(
            "AI & Systems Engineer | GenAI, RAG, Agentic AI & Full-Stack Delivery",
            styles["subtitle"],
        ),
    ]

    target = " | ".join(
        part
        for part in (role_title.strip(), company_name.strip())
        if part
    )
    if target:
        flowables.append(
            Paragraph(
                f"<b>Target:</b> {_paragraph_text(target)}",
                styles["target"],
            )
        )

    flowables.extend(
        (
            Paragraph(
                f'<link href="{html.escape(profile.github_url, quote=True)}">'
                "GitHub</link>  |  "
                f'<link href="{html.escape(profile.linkedin_url, quote=True)}">'
                "LinkedIn</link>  |  "
                f'<link href="{html.escape(profile.instagram_url, quote=True)}">'
                "Instagram</link>",
                styles["target"],
            ),
            Spacer(1, 5),
            _section_heading(styles, "TAILORED FIT"),
        )
    )

    ranked_items = _rank_items(selected_items, role_title, custom_note)
    fit_bullets = _fit_bullets(
        role_title,
        company_name,
        custom_note,
        ranked_items,
        ai_summary,
    )
    for bullet in fit_bullets:
        flowables.append(
            Paragraph(
                _paragraph_text(bullet),
                styles["bullet"],
                bulletText="•",
            )
        )

    flowables.append(_section_heading(styles, "SHORTLISTED PROJECTS & EXPERIENCE"))
    if ranked_items:
        for index, item in enumerate(ranked_items, start=1):
            flowables.extend(_item_flowables(item, index, styles))
    else:
        flowables.append(
            Paragraph(
                "No shortlisted projects or experience were supplied.",
                styles["body"],
            )
        )

    flowables.append(_section_heading(styles, "TECHNICAL SKILLS"))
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

    for group_name, skills in sorted(
        profile.skills_grouped.items(),
        key=skill_score,
        reverse=True,
    ):
        flowables.append(
            Paragraph(
                f"<b>{_paragraph_text(group_name)}:</b> "
                f"{_paragraph_text(', '.join(skills))}",
                styles["skill"],
            )
        )

    flowables.append(_section_heading(styles, "EDUCATION"))
    flowables.append(
        Paragraph(
            "<b>B.Tech in Computer Science &amp; Engineering (AI &amp; ML)</b>"
            " - SRM Institute of Science and Technology (SRMIST)"
            f" | Expected {profile.graduation_year} | CGPA: 9.42/10",
            styles["body"],
        )
    )

    document.build(flowables, onFirstPage=_header_footer, onLaterPages=_header_footer)
    return output_path
