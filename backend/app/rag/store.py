"""Store passage embeddings locally and retrieve them with LlamaIndex.

ChromaDB is the usual store for this kind of app, but its gRPC library is blocked
by Windows application control on this machine. LlamaIndex's file-backed index
keeps the same metadata filters and is saved under the data directory.
"""

import logging

from backend.app.windows_compat import prefer_pure_python_sqlalchemy

prefer_pure_python_sqlalchemy()

from llama_index.core import StorageContext, VectorStoreIndex, load_index_from_storage
from llama_index.core.schema import MetadataMode, TextNode
from llama_index.core.vector_stores import FilterOperator, MetadataFilter, MetadataFilters
from llama_index.embeddings.ollama import OllamaEmbedding

from backend.app.config import Settings
from backend.app.errors import ModelError
from backend.app.ollama_status import ensure_models
from backend.app.rag.types import Passage

logger = logging.getLogger(__name__)


class PaperIndex:
    def __init__(self, settings: Settings, embed_model=None):
        self.settings = settings
        self._check_models = embed_model is None
        self.embed_model = embed_model or OllamaEmbedding(
            model_name=settings.ollama_embed_model,
            base_url=settings.ollama_base_url,
        )
        self.persist_dir = settings.resolved_data_dir() / "index"
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self._index = self._load()

    def _load(self):
        if not (self.persist_dir / "docstore.json").exists():
            return None
        storage = StorageContext.from_defaults(persist_dir=str(self.persist_dir))
        return load_index_from_storage(storage, embed_model=self.embed_model)

    def _persist(self) -> None:
        if self._index is not None:
            self._index.storage_context.persist(persist_dir=str(self.persist_dir))

    def add(self, passages: list[Passage]) -> None:
        if not passages:
            return
        if self._check_models:
            ensure_models(self.settings, need_chat=False, need_embed=True)
        nodes = [_node(passage) for passage in passages]
        batch = self.settings.embed_batch_size
        try:
            for start in range(0, len(nodes), batch):
                chunk = nodes[start : start + batch]
                if self._index is None:
                    self._index = VectorStoreIndex(chunk, embed_model=self.embed_model)
                else:
                    self._index.insert_nodes(chunk)
            self._persist()
        except Exception as exc:
            logger.exception("Embedding failed")
            self.delete([passage.chunk_id for passage in passages])
            raise ModelError(_embed_error(self.settings, exc)) from exc

    def delete(self, chunk_ids: list[str]) -> None:
        if not chunk_ids or self._index is None:
            return
        try:
            self._index.delete_nodes(chunk_ids, delete_from_docstore=True)
            self._persist()
        except Exception:
            logger.exception("Could not delete vectors for %s", chunk_ids)

    def search(self, query: str, paper_ids: list[str] | None, top_k: int) -> list[Passage]:
        if self._index is None:
            return []
        if self._check_models:
            ensure_models(self.settings, need_chat=False, need_embed=True)
        filters = _paper_filters(paper_ids)
        try:
            nodes = self._index.as_retriever(similarity_top_k=top_k, filters=filters).retrieve(query)
        except Exception:
            logger.exception("Filtered retrieval failed")
            nodes = []
        passages = _passages_from_nodes(nodes, paper_ids)
        if paper_ids and not passages:
            broader = self._index.as_retriever(similarity_top_k=max(top_k * 10, 30)).retrieve(query)
            passages = _passages_from_nodes(broader, paper_ids)
        return passages[:top_k]


def _node(passage: Passage) -> TextNode:
    return TextNode(
        id_=passage.chunk_id,
        text=passage.text,
        metadata={
            "paper_id": passage.doc_id,
            "filename": passage.filename,
            "page": passage.page,
            "chunk_id": passage.chunk_id,
        },
        excluded_embed_metadata_keys=["paper_id", "filename", "page", "chunk_id"],
        excluded_llm_metadata_keys=["paper_id", "filename", "page", "chunk_id"],
    )


def _paper_filters(paper_ids: list[str] | None) -> MetadataFilters | None:
    if not paper_ids:
        return None
    if len(paper_ids) == 1:
        return MetadataFilters(filters=[MetadataFilter(key="paper_id", value=paper_ids[0])])
    return MetadataFilters(
        filters=[MetadataFilter(key="paper_id", value=list(paper_ids), operator=FilterOperator.IN)]
    )


def _passages_from_nodes(nodes, paper_ids: list[str] | None) -> list[Passage]:
    allowed = set(paper_ids) if paper_ids else None
    passages: list[Passage] = []
    seen: set[str] = set()
    for node in nodes:
        passage = _passage_from_node(node)
        if passage is None or passage.chunk_id in seen:
            continue
        if allowed is not None and passage.doc_id not in allowed:
            continue
        seen.add(passage.chunk_id)
        passages.append(passage)
    return passages


def _passage_from_node(node) -> Passage | None:
    metadata = node.metadata or {}
    chunk_id = str(metadata.get("chunk_id") or getattr(node, "node_id", "") or "")
    paper_id = metadata.get("paper_id")
    filename = metadata.get("filename")
    page = metadata.get("page")
    text = (getattr(node, "text", None) or node.get_content(metadata_mode=MetadataMode.NONE) or "").strip()
    if not chunk_id or not paper_id or not filename or page is None or not text:
        return None
    try:
        page_number = int(float(page))
    except (TypeError, ValueError):
        return None
    return Passage(
        chunk_id=chunk_id,
        doc_id=str(paper_id),
        filename=str(filename),
        page=page_number,
        text=text,
    )


def _embed_error(settings: Settings, exc: Exception) -> str:
    message = str(exc).lower()
    if "connection" in message or "refused" in message or "10061" in message:
        return "Ollama is not running. Open the Ollama app and try again."
    if "not found" in message or "404" in message:
        return f"The embedding model is not installed. Run ollama pull {settings.ollama_embed_model}."
    return "The papers could not be indexed. Check that Ollama is running and try again."
