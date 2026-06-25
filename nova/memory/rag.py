import os
from pathlib import Path
from typing import List, Dict, Any, Optional
import chromadb
import chromadb.utils.embedding_functions as embedding_functions
from config.settings import settings
from utils.logger import logger
import markdown
import re

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

class RAGManager:
    def __init__(self):
        self.db_dir = settings.db_path.parent / ".nova_rag"
        self.db_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            self.client = chromadb.PersistentClient(path=str(self.db_dir))
            # Use Ollama for embeddings
            self.embed_fn = embedding_functions.OllamaEmbeddingFunction(
                url=f"{settings.ollama_base}/api/embeddings",
                model_name="nomic-embed-text" # Standard Ollama embedding model
            )
            self.collection = self.client.get_or_create_collection(
                name="nova_knowledge_base",
                embedding_function=self.embed_fn
            )
            logger.info("ChromaDB RAG initialized successfully.")
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            self.client = None
            self.collection = None

    def _chunk_text(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """Splits text into overlapping chunks."""
        words = text.split()
        chunks = []
        for i in range(0, len(words), chunk_size - overlap):
            chunk = " ".join(words[i:i + chunk_size])
            chunks.append(chunk)
        return chunks

    def _extract_text_from_pdf(self, file_path: Path) -> str:
        if not PdfReader:
            logger.warning("pypdf not installed. Cannot read PDF.")
            return ""
        text = ""
        try:
            reader = PdfReader(str(file_path))
            for page in reader.pages:
                text += page.extract_text() + "\n"
        except Exception as e:
            logger.error(f"Error reading PDF {file_path}: {e}")
        return text

    def _extract_text_from_markdown(self, file_path: Path) -> str:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                md_text = f.read()
                # Strip HTML tags
                html = markdown.markdown(md_text)
                text = re.sub(r'<[^>]+>', '', html)
                return text
        except Exception as e:
            logger.error(f"Error reading Markdown {file_path}: {e}")
            return ""

    def _extract_text_from_source(self, file_path: Path) -> str:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error reading Source Code {file_path}: {e}")
            return ""

    def ingest_file(self, file_path: str, workspace_id: Optional[int] = None) -> int:
        """Reads a file, chunks it, and stores in ChromaDB. Returns number of chunks ingested."""
        if not self.collection:
            return 0

        path = Path(file_path)
        if not path.exists() or not path.is_file():
            logger.warning(f"File not found for RAG ingestion: {file_path}")
            return 0

        ext = path.suffix.lower()
        if ext == ".pdf":
            content = self._extract_text_from_pdf(path)
        elif ext in [".md", ".txt"]:
            content = self._extract_text_from_markdown(path)
        elif ext in [".py", ".js", ".ts", ".java", ".cpp", ".c", ".html", ".css", ".json"]:
            content = self._extract_text_from_source(path)
        else:
            logger.warning(f"Unsupported file type for RAG: {ext}")
            return 0

        if not content.strip():
            return 0

        chunks = self._chunk_text(content)
        ids = [f"{path.name}_{i}" for i in range(len(chunks))]
        metadatas = [{"source": str(path), "workspace_id": workspace_id or -1} for _ in range(len(chunks))]

        try:
            self.collection.add(
                documents=chunks,
                metadatas=metadatas,
                ids=ids
            )
            logger.info(f"Ingested {len(chunks)} chunks from {path.name}")
            return len(chunks)
        except Exception as e:
            logger.error(f"Error adding chunks to ChromaDB: {e}")
            return 0

    def query(self, text_query: str, n_results: int = 3, workspace_id: Optional[int] = None) -> List[str]:
        """Performs semantic search."""
        if not self.collection:
            return []

        where_clause = {"workspace_id": workspace_id} if workspace_id else None

        try:
            results = self.collection.query(
                query_texts=[text_query],
                n_results=n_results,
                where=where_clause
            )
            
            docs = results.get("documents", [])
            if docs and len(docs) > 0:
                return docs[0]  # First query's results
            return []
        except Exception as e:
            logger.error(f"Error querying ChromaDB: {e}")
            return []

rag_manager = RAGManager()
