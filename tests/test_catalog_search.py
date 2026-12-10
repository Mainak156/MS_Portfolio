from unittest import TestCase

from app.catalog_search import filter_catalog
from app.models import CatalogItem, ProfileData


class CatalogSearchTests(TestCase):
    def setUp(self) -> None:
        rag_item = CatalogItem(
            id="rag",
            title="Evidence Framework",
            category="project",
            domain_tags=["RAG & LLM Reliability"],
            is_featured_domain=True,
            priority_rank=1,
            subtitle="Personal project",
            summary="A citation-first framework.",
            highlights=["Architectural retrieval and verification"],
            tech_stack=["Python", "ChromaDB"],
        )
        other_item = CatalogItem(
            id="other",
            title="Dashboard",
            category="project",
            domain_tags=["Full-Stack & Enterprise Systems"],
            is_featured_domain=False,
            priority_rank=2,
            subtitle="Work",
            summary="A web dashboard.",
            highlights=["Role-based access"],
            tech_stack=["Laravel"],
        )
        self.profile = ProfileData(
            name="Test",
            headline="Engineer",
            graduation_year=2027,
            email="test@example.com",
            phone="",
            location="",
            github_url="",
            linkedin_url="",
            instagram_url="",
            elevator_pitch="",
            skills_grouped={},
            languages=[],
            featured_items=[rag_item, other_item],
            secondary_items=[],
            archive_entries=[],
        )

    def test_filter_catalog_matches_query_case_insensitively(self) -> None:
        featured, _, _ = filter_catalog(
            self.profile,
            domain=None,
            category=None,
            query="rag",
        )
        self.assertEqual([item.id for item in featured], ["rag"])

    def test_filter_catalog_matches_architectural_highlight(self) -> None:
        featured, _, _ = filter_catalog(
            self.profile,
            domain=None,
            category=None,
            query="architectural",
        )
        self.assertEqual([item.id for item in featured], ["rag"])
