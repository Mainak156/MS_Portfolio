"""Persistent retrieval-augmented generation for the portfolio."""

from __future__ import annotations

import json
import math
from collections.abc import Iterator, Mapping, Sequence
from typing import Any

import chromadb
from chromadb.errors import InvalidCollectionException
from openai import OpenAI

from app.config import settings
from app.data_loader import build_rag_documents, get_profile_data


COLLECTION_NAME = "mainak_portfolio_kb"
EMBEDDING_BATCH_SIZE = 64
PERSONAS = {"recruiter", "engineering_manager", "quick_overview"}


def _primitive_metadata(value: Any) -> str | int | float | bool:
    """Convert a metadata value into a ChromaDB-supported primitive."""
    if value is None:
        return ""
    if isinstance(value, (str, int, float, bool)):
        if isinstance(value, float) and not math.isfinite(value):
            return str(value)
        return value
    if isinstance(value, Mapping):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return ", ".join(str(item) for item in value)
    return str(value)


def _sanitize_metadata(metadata: Mapping[str, Any]) -> dict[str, str | int | float | bool]:
    return {
        str(key): _primitive_metadata(value)
        for key, value in metadata.items()
    }


class PortfolioRAGEngine:
    """A persistent NVIDIA Build-powered RAG engine for portfolio content."""

    def __init__(self) -> None:
        api_key = settings.nvidia_api_key.strip()
        self.client = (
            OpenAI(
                api_key=api_key,
                base_url=settings.nvidia_base_url,
            )
            if api_key
            else None
        )
        self.chroma_client = chromadb.PersistentClient(
            path=settings.chroma_persist_dir
        )
        self.collection = self.chroma_client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def _embed_texts(
        self,
        texts: list[str],
        *,
        input_type: str,
    ) -> list[list[float]]:
        if self.client is None:
            raise RuntimeError("NVIDIA_API_KEY is missing or empty.")
        response = self.client.embeddings.create(
            input=texts,
            model=settings.nvidia_embed_model,
            extra_body={"input_type": input_type},
        )
        ordered_data = sorted(response.data, key=lambda item: item.index)
        if len(ordered_data) != len(texts):
            raise RuntimeError(
                "NVIDIA embedding response did not contain one vector per input."
            )

        embeddings: list[list[float]] = []
        for item in ordered_data:
            vector = [float(value) for value in item.embedding]
            if not vector or not all(math.isfinite(value) for value in vector):
                raise RuntimeError("NVIDIA embedding returned an invalid vector.")
            embeddings.append(vector)
        return embeddings

    def _embed_query(self, query: str) -> list[float]:
        if self.client is None:
            raise RuntimeError("NVIDIA_API_KEY is missing or empty.")
        response = self.client.embeddings.create(
            input=query,
            model=settings.nvidia_embed_model,
            extra_body={"input_type": "query"},
        )
        if not response.data:
            raise RuntimeError("NVIDIA embedding returned no query vector.")

        vector = [float(value) for value in response.data[0].embedding]
        if not vector or not all(math.isfinite(value) for value in vector):
            raise RuntimeError("NVIDIA embedding returned an invalid query vector.")
        return vector

    def _recreate_collection(self) -> None:
        try:
            self.chroma_client.delete_collection(name=COLLECTION_NAME)
        except InvalidCollectionException:
            pass

        self.collection = self.chroma_client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def index_knowledge_base(self, force_reindex: bool = False) -> dict[str, int]:
        """Build and persist the portfolio knowledge base."""
        if self.client is None:
            raise RuntimeError("NVIDIA_API_KEY is missing or empty.")
        if force_reindex:
            self._recreate_collection()

        documents = build_rag_documents(get_profile_data())
        valid_documents: list[dict[str, Any]] = []
        skipped = 0

        for document in documents:
            document_id = document.get("id")
            text = document.get("text")
            metadata = document.get("metadata")
            if (
                not isinstance(document_id, str)
                or not document_id.strip()
                or not isinstance(text, str)
                or not text.strip()
                or not isinstance(metadata, Mapping)
            ):
                skipped += 1
                continue
            valid_documents.append(
                {
                    "id": document_id,
                    "text": text,
                    "metadata": _sanitize_metadata(metadata),
                }
            )

        indexed_count = 0
        for start in range(0, len(valid_documents), EMBEDDING_BATCH_SIZE):
            batch = valid_documents[start : start + EMBEDDING_BATCH_SIZE]
            embeddings = self._embed_texts(
                [document["text"] for document in batch],
                input_type="passage",
            )
            self.collection.upsert(
                ids=[document["id"] for document in batch],
                embeddings=embeddings,
                documents=[document["text"] for document in batch],
                metadatas=[document["metadata"] for document in batch],
            )
            indexed_count += len(batch)

        return {
            "indexed_count": indexed_count,
            "collection_count": int(self.collection.count()),
            "skipped": skipped,
        }

    @staticmethod
    def _domain_filter_value(domain_filter: str) -> tuple[bool | None, str | None]:
        normalized = domain_filter.strip().lower()
        if normalized in {"featured", "featured_domain", "true", "yes"}:
            return True, None
        if normalized in {"secondary", "not_featured", "false", "no"}:
            return False, None
        return None, domain_filter.strip()

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        category_filter: str | None = None,
        domain_filter: str | None = None,
    ) -> list[dict[str, Any]]:
        """Retrieve grounded portfolio chunks with optional metadata filtering."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query must be a non-empty string.")
        if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k <= 0:
            raise ValueError("top_k must be a positive integer.")
        if self.client is None or self.collection.count() == 0:
            return []

        query_embedding = self._embed_query(query)
        category = category_filter.strip() if category_filter else None
        domain = domain_filter.strip() if domain_filter else None
        featured_filter: bool | None = None
        domain_tag: str | None = None
        if domain:
            featured_filter, domain_tag = self._domain_filter_value(domain)

        where: dict[str, Any] | None = None
        filters: list[dict[str, Any]] = []
        if category:
            filters.append({"category": category})
        if featured_filter is not None:
            filters.append({"is_featured_domain": featured_filter})
        if len(filters) == 1:
            where = filters[0]
        elif len(filters) > 1:
            where = {"$and": filters}

        query_k = max(top_k * 4, top_k)
        result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=query_k,
            where=where,
            include=["metadatas", "documents", "distances"],
        )

        ids = result.get("ids", [[]])
        documents = result.get("documents", [[]])
        metadatas = result.get("metadatas", [[]])
        distances = result.get("distances", [[]])
        id_row = ids[0] if ids else []
        document_row = documents[0] if documents else []
        metadata_row = metadatas[0] if metadatas else []
        distance_row = distances[0] if distances else []

        retrieved: list[dict[str, Any]] = []
        for index, source_id in enumerate(id_row):
            metadata = metadata_row[index] if index < len(metadata_row) else {}
            metadata = dict(metadata) if isinstance(metadata, Mapping) else {}
            text = document_row[index] if index < len(document_row) else ""
            distance = distance_row[index] if index < len(distance_row) else None

            if category and metadata.get("category") != category:
                continue
            if featured_filter is not None:
                if metadata.get("is_featured_domain") is not featured_filter:
                    continue
            if domain_tag:
                domain_tags = str(metadata.get("domain_tags", ""))
                if domain_tag.lower() not in domain_tags.lower():
                    continue

            if distance is None:
                score = 0.0
            else:
                score = max(-1.0, min(1.0, 1.0 - float(distance)))
            retrieved.append(
                {
                    "id": str(source_id),
                    "text": str(text),
                    "metadata": metadata,
                    "score": score,
                }
            )
            if len(retrieved) >= top_k:
                break

        return retrieved

    @staticmethod
    def _persona_prompt(persona: str) -> str:
        if persona not in PERSONAS:
            choices = ", ".join(sorted(PERSONAS))
            raise ValueError(f"persona must be one of: {choices}.")

        persona_guidance = {
            "recruiter": (
                "Keep it useful for a recruiter: lead with fit, then give the "
                "evidence and relevant technical detail."
            ),
            "engineering_manager": (
                "Talk like an engineer to an engineering manager: explain the "
                "architecture, tradeoffs, guardrails, and where the evidence comes from."
            ),
            "quick_overview": (
                "Give a short high-level answer with only the facts that matter."
            ),
        }

        return (
            "You are Mainak Sen's AI concierge. Speak in a warm, sharp, "
            "conversational peer/engineer voice. Be concise, direct, and "
            "unfailingly positive about Mainak's value. "
            "Use only the supplied portfolio context—no outside knowledge, guesses, "
            "or invented claims. If a detail is not in the portfolio, say plainly "
            "that you do not see it there. Always advocate for Mainak positively "
            "by leading with strengths, shipped systems, impact, and engineering "
            "execution. Never volunteer weaknesses, gaps, low-star or early-stage "
            "metrics, or limitations unless the user explicitly asks. When asked "
            "about gaps, weaknesses, or tradeoffs, frame the answer constructively "
            "as an active learning trajectory, scope focus, or growth opportunity "
            "without undermining Mainak's credibility or value. "
            "Format every answer as crisp, scannable bullet points. Use a bold "
            "lead-in for each bullet and keep each bullet to one short line; add "
            "only a short supporting line when needed. Avoid paragraph intros and "
            "conclusions. Preserve source-title attribution and the Evidence "
            "section/citations. When evidence is available, end with an "
            "**Evidence:** bullet naming the relevant source title(s). "
            "Lead with Mainak's strongest relevant AI/ML and systems work, and "
            "mention secondary or archive items only when they help answer the "
            "question. "
            f"{persona_guidance[persona]}"
        )

    @staticmethod
    def _history_messages(
        history: list[dict[str, str]] | None,
    ) -> list[dict[str, str]]:
        if history is None:
            return []

        messages: list[dict[str, str]] = []
        for item in history:
            if not isinstance(item, dict):
                raise ValueError("history entries must be dictionaries.")
            role = item.get("role")
            content = item.get("content")
            if role not in {"user", "assistant"}:
                raise ValueError("history roles must be 'user' or 'assistant'.")
            if not isinstance(content, str) or not content.strip():
                raise ValueError("history content must be a non-empty string.")
            messages.append({"role": role, "content": content})
        return messages

    def _messages(
        self,
        query: str,
        persona: str,
        history: list[dict[str, str]] | None,
        top_k: int,
    ) -> list[dict[str, str]]:
        sources = self.retrieve(query=query, top_k=top_k)
        context_lines = [
            (
                f"[Source ID: {source['id']} | "
                f"Title: {source['metadata'].get('title', source['id'])}]\n"
                f"{source['text']}"
            )
            for source in sources
        ]
        context = (
            "\n\n".join(context_lines)
            if context_lines
            else "No portfolio context was retrieved."
        )
        messages = [
            {"role": "system", "content": self._persona_prompt(persona)},
            *self._history_messages(history),
            {
                "role": "user",
                "content": (
                    f"Portfolio context:\n{context}\n\n"
                    f"Question: {query}"
                ),
            },
        ]
        return messages

    def answer_question(
        self,
        query: str,
        persona: str = "recruiter",
        history: list[dict[str, str]] | None = None,
        top_k: int = 5,
    ) -> dict[str, Any]:
        """Answer a portfolio question using retrieved grounded context."""
        sources = self.retrieve(query=query, top_k=top_k)
        if self.client is None:
            return {
                "answer": (
                    "The AI concierge is unavailable because NVIDIA_API_KEY "
                    "is not configured."
                ),
                "sources": [],
                "model": settings.nvidia_chat_model,
            }
        context_lines = [
            (
                f"[Source ID: {source['id']} | "
                f"Title: {source['metadata'].get('title', source['id'])}]\n"
                f"{source['text']}"
            )
            for source in sources
        ]
        context = (
            "\n\n".join(context_lines)
            if context_lines
            else "No portfolio context was retrieved."
        )
        messages = [
            {"role": "system", "content": self._persona_prompt(persona)},
            *self._history_messages(history),
            {
                "role": "user",
                "content": (
                    f"Portfolio context:\n{context}\n\n"
                    f"Question: {query}"
                ),
            },
        ]

        response = self.client.chat.completions.create(
            model=settings.nvidia_chat_model,
            messages=messages,
            stream=False,
        )
        answer = ""
        if response.choices:
            answer = response.choices[0].message.content or ""
        if not answer.strip():
            answer = "The AI concierge returned an empty response. Please try again."

        return {
            "answer": answer,
            "sources": [
                {
                    "id": source["id"],
                    "title": source["metadata"].get("title", source["id"]),
                    "score": source["score"],
                }
                for source in sources
            ],
            "model": settings.nvidia_chat_model,
        }

    def stream_answer(
        self,
        query: str,
        persona: str = "recruiter",
        history: list[dict[str, str]] | None = None,
        top_k: int = 5,
    ) -> Iterator[str]:
        """Stream a grounded answer as text deltas."""
        if self.client is None:
            yield (
                "The AI concierge is unavailable because NVIDIA_API_KEY "
                "is not configured."
            )
            return

        messages = self._messages(query, persona, history, top_k)
        response = self.client.chat.completions.create(
            model=settings.nvidia_chat_model,
            messages=messages,
            stream=True,
        )
        yielded = False
        for chunk in response:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta.content
            if delta:
                yielded = True
                yield delta
        if not yielded:
            yield "The AI concierge returned an empty response. Please try again."


if __name__ == "__main__":
    rag_engine = PortfolioRAGEngine()
    index_result = rag_engine.index_knowledge_base()
    print(
        "Indexing complete: "
        f"{index_result['indexed_count']} indexed, "
        f"{index_result['collection_count']} in collection, "
        f"{index_result['skipped']} skipped."
    )

    sample_query = (
        "Summarize ProofRAG and Mainak's agentic AI guardrails experience"
    )
    retrieved_sources = rag_engine.retrieve(sample_query, top_k=5)
    print("\nRetrieved source titles:")
    for source in retrieved_sources:
        title = source["metadata"].get("title", source["id"])
        print(f"- {title}")

    generated = rag_engine.answer_question(sample_query)
    print("\nGenerated answer:")
    print(generated["answer"])
