
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter

import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

from src.commons.util import config_loader


@dataclass
class Passage:
    text: str
    page: int
    chunk_id: int


class PDFRAG:
    def __init__(
        self,
        embed_model: str = config_loader.load_config()['llm']['embedder']['name'],
        chunk_size: int = config_loader.load_config()['llm']['embedder']['chunk-size'],
        chunk_overlap: int = config_loader.load_config()['llm']['embedder']['chunk-overlap'],
        normalize_embeddings: bool = True
    ):

        """
        with_llm=False — можно искать и возвращать пассажи без LLM (детерминизм).
        """
        self.embedder = SentenceTransformer(embed_model)
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.normalize_embeddings = normalize_embeddings

        self.index: Optional[faiss.Index] = None
        self.passages: List[Passage] = []

    def ingest_pdf(self, pdf_path: str):
        """
        Читает PDF → извлекает текст постранично → режет на чанки → строит индекс.
        """
        pages = self._extract_pages(pdf_path)
        self.passages = self._chunk_pages(pages)
        self._build_index(self.passages)

    def _extract_pages(self, pdf_path: str) -> List[Tuple[int, str]]:
        """
        Возвращает список (page_number, text). Если попадаются "пустые" страницы,
        можно дополнить OCR (см. комментарии ниже).
        """
        reader = PdfReader(pdf_path)
        out = []
        for i, page in enumerate(reader.pages):
            # pypdf возвращает «как есть»; для сканов может быть пусто.
            text = page.extract_text() or ""
            # Нормализация пробелов
            text = " ".join(text.split())
            out.append((i + 1, text))
        return out

    def _chunk_pages(self, pages: List[Tuple[int, str]]) -> List[Passage]:
        """
        Делит каждую страницу на перекрывающиеся чанки.
        RecursiveCharacterTextSplitter справедливо работает для русского.
        """
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        passages: List[Passage] = []
        chunk_id = 0
        for page_num, page_text in pages:
            if not page_text:
                continue
            chunks = splitter.split_text(page_text)
            for ch in chunks:
                passages.append(Passage(text=ch, page=page_num, chunk_id=chunk_id))
                chunk_id += 1
        return passages

    def _build_index(self, passages: List[Passage]):
        """
        Индексация
        """
        texts = [p.text for p in passages]
        # E5-модели: добавка "passage: " улучшает качество
        to_encode = [f"passage: {t}" for t in texts]
        emb = self.embedder.encode(
            to_encode,
            normalize_embeddings=self.normalize_embeddings,
            show_progress_bar=True,
        )
        emb = np.asarray(emb, dtype="float32")
        dim = emb.shape[1]
        self.index = faiss.IndexFlatIP(dim)  # IP хорошо сочетается с normalized
        self.index.add(emb)

    def search_text(self, question: str, k: int = 3) -> str:
        hits = self._search(question, k)
        if not hits:
            return "Не найдено релевантных фрагментов."
        context_blocks = []
        for score, p in hits:
            header = f"[Стр. {p.page}, score={score:.3f}]"
            context_blocks.append(f"{header}\n{p.text}")
        context = "\n\n---\n\n".join(context_blocks)
        return context

    def _search(self, query: str, k: int) -> List[Tuple[float, Passage]]:
        """
        Возвращает top-K (score, Passage). Score - косинус при normalize=True.
        """
        if self.index is None:
            raise RuntimeError("Индекс не построен. Сначала вызовите ingest_pdf().")

        q = f"query: {query}"
        q_emb = self.embedder.encode([q], normalize_embeddings=self.normalize_embeddings)
        q_emb = np.asarray(q_emb, dtype="float32")
        D, I = self.index.search(q_emb, k)
        results = []
        for score, idx in zip(D[0], I[0]):
            if idx < 0:
                continue
            results.append((float(score), self.passages[idx]))
        return results
