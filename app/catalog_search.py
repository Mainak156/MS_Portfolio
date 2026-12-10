"""Catalog filtering helpers shared by the API and tests."""

from app.models import ArchiveEntry, CatalogItem, ProfileData


def filter_catalog(
    profile: ProfileData,
    domain: str | None,
    category: str | None,
    query: str | None = None,
) -> tuple[list[CatalogItem], list[CatalogItem], list[ArchiveEntry]]:
    featured = profile.featured_items
    secondary = profile.secondary_items
    domain_key = domain.strip().lower() if domain else ""
    category_key = category.strip().lower() if category else ""
    query_key = query.strip().lower() if query else ""

    def matches(item: CatalogItem) -> bool:
        domain_match = (
            not domain_key
            or domain_key in {"all domain", "all domains"}
            or any(domain_key in tag.lower() for tag in item.domain_tags)
        )
        category_match = (
            not category_key or category_key == item.category.lower()
        )
        searchable = " ".join(
            [
                item.title,
                item.subtitle,
                item.summary,
                item.category,
                item.primary_language,
                item.proof_label,
                *item.domain_tags,
                *item.tech_stack,
                *item.highlights,
                *item.topics,
            ]
        ).lower()
        query_match = not query_key or query_key in searchable
        return domain_match and category_match and query_match

    return (
        [item for item in featured if matches(item)],
        [item for item in secondary if matches(item)],
        profile.archive_entries,
    )
