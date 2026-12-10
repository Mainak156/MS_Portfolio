from typing import Any

from app.models import CatalogItem, ProfileData
from data.portfolio_data import PROFILE_DATA


RAGDocument = dict[str, Any]


def get_profile_data() -> ProfileData:
    """Return an isolated copy of the structured portfolio profile."""
    return PROFILE_DATA.model_copy(deep=True)


def _slugify(value: str) -> str:
    return "-".join(
        character.lower()
        for character in value.replace("/", " ").replace("&", " ").split()
        if character
    )


def _catalog_document(item: CatalogItem) -> RAGDocument:
    location = f"\nLocation: {item.location}" if item.location else ""
    proof = f"\nProof: {item.proof_label}" if item.proof_label else ""
    url = f"\nReference: {item.url}" if item.url else ""
    language = (
        f"\nPrimary language: {item.primary_language}"
        if item.primary_language
        else ""
    )
    topics = f"\nTopics: {', '.join(item.topics)}" if item.topics else ""
    stars = f"\nGitHub stars: {item.stars}" if item.url else ""
    text = (
        f"Portfolio item: {item.title}\n"
        f"Category: {item.category}\n"
        f"Subtitle: {item.subtitle}{location}\n"
        f"Domains: {', '.join(item.domain_tags)}\n"
        f"Summary: {item.summary}\n"
        f"Highlights:\n- " + "\n- ".join(item.highlights) + "\n"
        f"Technology stack: {', '.join(item.tech_stack)}"
        f"{proof}{url}{language}{topics}{stars}"
    )
    metadata: dict[str, Any] = {
        "source_type": "catalog_item",
        "item_id": item.id,
        "title": item.title,
        "category": item.category,
        "subtitle": item.subtitle,
        "location": item.location,
        "domain_tags": ", ".join(item.domain_tags),
        "is_featured_domain": item.is_featured_domain,
        "priority_rank": item.priority_rank,
        "proof_label": item.proof_label,
        "url": item.url,
        "primary_language": item.primary_language,
        "topics": ", ".join(item.topics),
        "stars": item.stars,
    }
    return {
        "id": f"catalog-{item.id}",
        "text": text,
        "metadata": metadata,
    }


def build_rag_documents(profile: ProfileData) -> list[RAGDocument]:
    """Build citation-ready ChromaDB documents from the profile."""
    documents: list[RAGDocument] = []

    for item in profile.all_catalog_items():
        documents.append(_catalog_document(item))

    for group_name, skills in profile.skills_grouped.items():
        group_id = _slugify(group_name)
        documents.append(
            {
                "id": f"skill-{group_id}",
                "text": (
                    f"Skill group: {group_name}\n"
                    f"Skills: {', '.join(skills)}\n"
                    f"Profile: {profile.name} — {profile.headline}"
                ),
                "metadata": {
                    "source_type": "skill_group",
                    "group": group_name,
                    "skills": ", ".join(skills),
                    "profile_name": profile.name,
                },
            }
        )

    for entry in profile.archive_entries:
        entry_id = _slugify(entry.title)
        detail = f"\nDetail: {entry.detail}" if entry.detail else ""
        documents.append(
            {
                "id": f"archive-{entry.section}-{entry_id}",
                "text": (
                    f"Archive entry ({entry.section.replace('_', ' ')}): "
                    f"{entry.title}\n"
                    f"Meta: {entry.meta}{detail}"
                ),
                "metadata": {
                    "source_type": "archive_entry",
                    "section": entry.section,
                    "title": entry.title,
                    "meta": entry.meta,
                    "detail": entry.detail,
                },
            }
        )

    return documents
