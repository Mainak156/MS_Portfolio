from typing import Literal

from pydantic import BaseModel


CatalogCategory = Literal[
    "experience",
    "project",
    "education",
    "certification",
    "archive",
]
ArchiveSection = Literal[
    "conferences_workshops",
    "volunteering",
    "school_tests",
    "extracurriculars",
    "interests",
]


class CatalogItem(BaseModel):
    id: str
    title: str
    category: CatalogCategory
    domain_tags: list[str]
    is_featured_domain: bool
    priority_rank: int
    subtitle: str
    location: str = ""
    summary: str
    highlights: list[str]
    tech_stack: list[str]
    proof_label: str = ""
    url: str = ""
    primary_language: str = ""
    topics: list[str] = []
    stars: int = 0

    def get(self, key: str, default: object = None) -> object:
        if key == "domain":
            return self.domain_tags[0] if self.domain_tags else default
        return self.model_dump().get(key, default)


class ArchiveEntry(BaseModel):
    section: ArchiveSection
    title: str
    meta: str
    detail: str = ""


class ProfileData(BaseModel):
    name: str
    headline: str
    graduation_year: int
    email: str
    phone: str
    location: str
    github_url: str
    linkedin_url: str
    instagram_url: str
    elevator_pitch: str
    skills_grouped: dict[str, list[str]]
    languages: list[str]
    featured_items: list[CatalogItem]
    secondary_items: list[CatalogItem]
    archive_entries: list[ArchiveEntry]

    def all_catalog_items(self) -> list[CatalogItem]:
        return sorted(
            [*self.featured_items, *self.secondary_items],
            key=lambda item: item.priority_rank,
        )

    def get(self, key: str, default: object = None) -> object:
        if key == "projects":
            return self.featured_items
        return self.model_dump().get(key, default)
