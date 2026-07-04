# backend/rag_engine.py
import os
import re
import json
import logging
from langchain_text_splitters import RecursiveCharacterTextSplitter
logger = logging.getLogger(__name__)

DOCUMENTS_DIR = "data/documents"
FAISS_INDEX_DIR = "data/faiss_index"
LOCAL_INDEX_FILE = "data/local_index.json"

# Ensure directories exist
os.makedirs(DOCUMENTS_DIR, exist_ok=True)
os.makedirs(os.path.dirname(FAISS_INDEX_DIR), exist_ok=True)

class LocalBM25Retriever:
    """A lightweight BM25-like keyword retriever that runs entirely offline with zero dependencies."""
    def __init__(self):
        self.documents = []  # List of dicts: {"text": str, "metadata": dict}
        self.vocab = {}
        self.idf = {}
        self.doc_lengths = []
        self.avg_doc_len = 0

    def fit(self, documents: list):
        self.documents = documents
        if not documents:
            return
            
        doc_count = len(documents)
        self.doc_lengths = [len(self._tokenize(doc["text"])) for doc in documents]
        self.avg_doc_len = sum(self.doc_lengths) / doc_count
        
        # Calculate term frequencies and document frequencies
        df = {}
        for doc in documents:
            tokens = set(self._tokenize(doc["text"]))
            for token in tokens:
                df[token] = df.get(token, 0) + 1
                
        # Calculate IDF
        import math
        for token, freq in df.items():
            self.idf[token] = math.log((doc_count - freq + 0.5) / (freq + 0.5) + 1.0)
            
    def _tokenize(self, text: str) -> list:
        return re.findall(r"\w+", text.lower())

    def retrieve(self, query: str, top_k: int = 3) -> list:
        if not self.documents:
            return []
            
        query_tokens = self._tokenize(query)
        scores = []
        k1 = 1.5
        b = 0.75
        
        for idx, doc in enumerate(self.documents):
            doc_tokens = self._tokenize(doc["text"])
            doc_len = len(doc_tokens)
            score = 0.0
            
            # Count terms in this document
            tf = {}
            for token in doc_tokens:
                tf[token] = tf.get(token, 0) + 1
                
            for token in query_tokens:
                if token not in self.idf:
                    continue
                term_tf = tf.get(token, 0)
                # BM25 formula
                numerator = self.idf[token] * term_tf * (k1 + 1)
                denominator = term_tf + k1 * (1 - b + b * doc_len / self.avg_doc_len)
                score += numerator / denominator
                
            scores.append((score, doc))
            
        # Sort by score descending
        scores.sort(key=lambda x: x[0], reverse=True)
        return [doc for score, doc in scores[:top_k] if score > 0]

    def save(self, filepath: str):
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.documents, f, ensure_ascii=False, indent=2)

    def load(self, filepath: str):
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                self.documents = json.load(f)
            self.fit(self.documents)


class RAGEngine:
    def __init__(self):
        self.api_key = os.environ.get("GOOGLE_API_KEY", "")
        self.use_vector_db = False
        self.vector_store = None
        self.local_retriever = LocalBM25Retriever()
        
        # Initialize
        self.initialize_engine()

    def initialize_engine(self):
        # Check if FAISS and Gemini Embeddings can be used
        if self.api_key:
            try:
                from langchain_google_genai import GoogleGenerativeAIEmbeddings
                from langchain_community.vectorstores import FAISS
                
                # Check if FAISS can load or is working
                embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001", google_api_key=self.api_key)
                
                if os.path.exists(os.path.join(FAISS_INDEX_DIR, "index.faiss")):
                    self.vector_store = FAISS.load_local(FAISS_INDEX_DIR, embeddings, allow_dangerous_deserialization=True)
                    self.use_vector_db = True
                    logger.info("Loaded FAISS Vector Store successfully.")
                else:
                    self.use_vector_db = False
            except Exception as e:
                logger.warning(f"Failed to load Vector Store (falling back to keyword search): {e}")
                self.use_vector_db = False
        
        # Load local keyword index anyway as secondary/fallback
        if not self.use_vector_db:
            if os.path.exists(LOCAL_INDEX_FILE):
                try:
                    self.local_retriever.load(LOCAL_INDEX_FILE)
                    logger.info("Loaded local keyword index successfully.")
                except Exception as e:
                    logger.error(f"Failed to load local keyword index: {e}")

    def ingest_documents(self) -> int:
        """Parses files in data/documents and rebuilds the index. Returns count of chunks created."""
        raw_documents = []
        
        # Check for files
        if not os.path.exists(DOCUMENTS_DIR):
            return 0
            
        for filename in os.listdir(DOCUMENTS_DIR):
            filepath = os.path.join(DOCUMENTS_DIR, filename)
            if not os.path.isfile(filepath):
                continue
                
            text = ""
            ext = os.path.splitext(filename)[1].lower()
            
            if ext in [".txt", ".md"]:
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        text = f.read()
                except Exception as e:
                    logger.error(f"Error reading file {filename}: {e}")
            elif ext == ".pdf":
                try:
                    import pypdf
                    reader = pypdf.PdfReader(filepath)
                    text_chunks = [page.extract_text() for page in reader.pages]
                    text = "\n".join(text_chunks)
                except ImportError:
                    logger.warning(f"pypdf not installed. Skipping PDF file: {filename}")
                    continue
                except Exception as e:
                    logger.error(f"Error reading PDF {filename}: {e}")
                    continue
            else:
                # Unsupported format
                continue
                
            if text.strip():
                raw_documents.append({"text": text, "metadata": {"source": filename}})
                
        if not raw_documents:
            return 0
            
        # Split documents into chunks
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=150)
        chunks = []
        for doc in raw_documents:
            split_texts = text_splitter.split_text(doc["text"])
            for t in split_texts:
                chunks.append({"text": t, "metadata": doc["metadata"]})
                
        # Index chunks
        # 1. Update local keyword search retriever
        self.local_retriever.fit(chunks)
        self.local_retriever.save(LOCAL_INDEX_FILE)
        
        # 2. Try building FAISS index if API Key is available
        self.api_key = os.environ.get("GOOGLE_API_KEY", "")
        if self.api_key:
            try:
                from langchain_google_genai import GoogleGenerativeAIEmbeddings
                from langchain_community.vectorstores import FAISS
                from langchain_core.documents import Document
                
                embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001", google_api_key=self.api_key)
                langchain_docs = [
                    Document(page_content=c["text"], metadata=c["metadata"]) for c in chunks
                ]
                
                self.vector_store = FAISS.from_documents(langchain_docs, embeddings)
                self.vector_store.save_local(FAISS_INDEX_DIR)
                self.use_vector_db = True
                logger.info("Built and saved FAISS vector index.")
            except Exception as e:
                logger.error(f"Failed to build FAISS Vector Store: {e}")
                self.use_vector_db = False
        else:
            self.use_vector_db = False
            
        return len(chunks)

    def retrieve_context(self, query: str, top_k: int = 3) -> str:
        """Retrieves relevant context based on query."""
        if self.use_vector_db and self.vector_store:
            try:
                docs = self.vector_store.similarity_search(query, k=top_k)
                context_parts = []
                for d in docs:
                    source = d.metadata.get("source", "Unknown")
                    context_parts.append(f"[Source: {source}]\n{d.page_content}")
                return "\n\n".join(context_parts)
            except Exception as e:
                logger.warning(f"FAISS search failed (falling back to keyword search): {e}")
                
        # Keyword retrieval fallback
        docs = self.local_retriever.retrieve(query, top_k=top_k)
        context_parts = []
        for d in docs:
            source = d["metadata"].get("source", "Unknown")
            context_parts.append(f"[Source: {source}]\n{d['text']}")
        return "\n\n".join(context_parts) if context_parts else "No relevant knowledge base reference found."
