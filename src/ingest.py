"""
Data Ingestion & Vector Indexing Module for SW403 RAG Requirements Clarifier.

Parses Software Requirements Specification (SRS) documents (.xml and .txt)
from data/raw_srs/, splits them into chunks (600 characters with 150 overlap),
computes dense vector embeddings locally using sentence-transformers (all-MiniLM-L6-v2),
and stores them persistently in ChromaDB (collection: srs_knowledge_base).
"""

import os
import re
import glob
import logging
from typing import List, Dict, Any, Optional
import xml.etree.ElementTree as ET

from dotenv import load_dotenv
import chromadb
from sentence_transformers import SentenceTransformer
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ingest")

# Configuration
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_RAW_DIR = os.getenv("DATA_RAW_DIR", os.path.join(BASE_DIR, "data", "raw_srs"))
CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIRECTORY", os.path.join(BASE_DIR, "chroma_db"))
COLLECTION_NAME = os.getenv("CHROMA_COLLECTION_NAME", "srs_knowledge_base")
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")

CHUNK_SIZE = 600
CHUNK_OVERLAP = 150


def ensure_default_data() -> None:
    """
    Ensures data/raw_srs directory exists and has at least the ISO 29148 rules
    and initial SRS baseline documents if empty.
    """
    os.makedirs(DATA_RAW_DIR, exist_ok=True)
    existing_files = [f for f in os.listdir(DATA_RAW_DIR) if f.endswith(('.xml', '.txt'))]
    if existing_files:
        logger.info(f"Found {len(existing_files)} existing raw SRS files in {DATA_RAW_DIR}")
        return

    logger.warning(f"No SRS files found in {DATA_RAW_DIR}. Generating baseline ISO 29148 rules and sample SRS...")

    rules_path = os.path.join(DATA_RAW_DIR, "iso_29148_rules.txt")
    with open(rules_path, "w", encoding="utf-8") as f:
        f.write(
            "ISO/IEC/IEEE 29148:2018 REQUIREMENTS ENGINEERING QUALITY CRITERIA:\n"
            "1. Singularity: Each requirement shall convey exactly one testable capability. Avoid compound 'and/or'.\n"
            "2. Conformance: Mandatory use of 'shall' for requirements, 'should' for goals, 'will' for statements of fact.\n"
            "3. Verifiability: Every requirement must have quantifiable, measurable acceptance criteria (e.g. latency <= 1.5s).\n"
            "4. Avoid Vagueness: Eliminate subjective words like 'fast', 'secure', 'user-friendly', 'easy', 'quickly', 'robust'.\n"
        )


def parse_xml_srs(file_path: str) -> List[Dict[str, Any]]:
    """
    Parses PURE XML format SRS documents. Extracts requirement text, IDs, and section domains.
    """
    documents = []
    filename = os.path.basename(file_path)
    try:
        tree = ET.parse(file_path)
        root = tree.getroot()

        title_elem = root.find("title")
        title = title_elem.text.strip() if title_elem is not None and title_elem.text else filename

        domain_elem = root.find("domain")
        domain = domain_elem.text.strip() if domain_elem is not None and domain_elem.text else "General Software"

        # Search for all requirement tags
        req_nodes = root.findall(".//requirement")
        if req_nodes:
            for idx, req in enumerate(req_nodes):
                req_id = req.attrib.get("id", f"{filename}_req_{idx+1}")
                text = " ".join("".join(req.itertext()).split())
                if text:
                    documents.append({
                        "content": f"Document: {title} | ID: {req_id} | Domain: {domain}\nRequirement: {text}",
                        "metadata": {
                            "source": filename,
                            "title": title,
                            "domain": domain,
                            "req_id": req_id,
                            "doc_type": "xml_pure"
                        }
                    })
        else:
            # Fallback for generic XML: extract all text content
            all_text = " ".join("".join(root.itertext()).split())
            if all_text:
                documents.append({
                    "content": f"Document: {title} | Domain: {domain}\n{all_text}",
                    "metadata": {
                        "source": filename,
                        "title": title,
                        "domain": domain,
                        "req_id": "full_xml",
                        "doc_type": "xml_generic"
                    }
                })
    except Exception as e:
        logger.error(f"Error parsing XML file {file_path}: {e}")
    return documents


def parse_txt_srs(file_path: str) -> List[Dict[str, Any]]:
    """
    Parses plain text SRS documents and ISO rules, separating paragraphs or requirement tags.
    """
    documents = []
    filename = os.path.basename(file_path)
    try:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            raw_content = f.read()

        # Extract domain/title heuristics if available
        title_match = re.search(r"System Name:\s*(.+)", raw_content)
        title = title_match.group(1).strip() if title_match else filename

        domain_match = re.search(r"Domain:\s*(.+)", raw_content)
        domain = domain_match.group(1).strip() if domain_match else "General Software"

        # Chunk by requirement IDs like [SRS-...] or paragraph blocks
        req_pattern = re.compile(r"(\[SRS-[A-Z]+-[A-Z]+-\d+\][^\n\r]+(?:\n(?!\n|\[SRS)[^\n\r]+)*)", re.MULTILINE)
        tagged_reqs = req_pattern.findall(raw_content)

        if tagged_reqs:
            for idx, req_str in enumerate(tagged_reqs):
                clean_text = " ".join(req_str.split())
                documents.append({
                    "content": f"Document: {title} | Domain: {domain}\n{clean_text}",
                    "metadata": {
                        "source": filename,
                        "title": title,
                        "domain": domain,
                        "req_id": f"txt_tag_{idx+1}",
                        "doc_type": "txt_tagged"
                    }
                })
        else:
            # Paragraph or section-based splitting
            paragraphs = [p.strip() for p in raw_content.split("\n\n") if p.strip()]
            for idx, para in enumerate(paragraphs):
                clean_text = " ".join(para.split())
                if len(clean_text) > 30:  # skip trivial headers
                    documents.append({
                        "content": f"Source: {filename}\n{clean_text}",
                        "metadata": {
                            "source": filename,
                            "title": title,
                            "domain": domain,
                            "req_id": f"txt_para_{idx+1}",
                            "doc_type": "txt_para"
                        }
                    })
    except Exception as e:
        logger.error(f"Error reading TXT file {file_path}: {e}")
    return documents


class SRSIngestor:
    """
    Coordinates chunking, local dense embedding with SentenceTransformers,
    and storage into persistent ChromaDB.
    """

    def __init__(
        self,
        persist_dir: str = CHROMA_PERSIST_DIR,
        collection_name: str = COLLECTION_NAME,
        model_name: str = EMBEDDING_MODEL_NAME
    ):
        self.persist_dir = persist_dir
        self.collection_name = collection_name
        self.model_name = model_name

        logger.info(f"Loading embedding model: {self.model_name}...")
        self.embedder = SentenceTransformer(self.model_name)
        logger.info("Embedding model loaded successfully.")

        os.makedirs(self.persist_dir, exist_ok=True)
        self.chroma_client = chromadb.PersistentClient(path=self.persist_dir)
        self.collection = self.chroma_client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "PURE SRS and ISO 29148 clauses"}
        )

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            separators=["\n\n", "\n", ". ", "; ", " ", ""]
        )

    def load_and_chunk_documents(self) -> List[Dict[str, Any]]:
        """
        Parses all raw SRS files from DATA_RAW_DIR and applies RecursiveCharacterTextSplitter.
        """
        ensure_default_data()
        raw_files = glob.glob(os.path.join(DATA_RAW_DIR, "*.*"))
        all_parsed_docs = []

        for file_path in raw_files:
            ext = os.path.splitext(file_path)[1].lower()
            if ext == ".xml":
                all_parsed_docs.extend(parse_xml_srs(file_path))
            elif ext == ".txt":
                all_parsed_docs.extend(parse_txt_srs(file_path))

        logger.info(f"Parsed {len(all_parsed_docs)} raw document items from {len(raw_files)} files.")

        final_chunks = []
        for doc in all_parsed_docs:
            sub_chunks = self.text_splitter.split_text(doc["content"])
            for sub_idx, sub_text in enumerate(sub_chunks):
                chunk_meta = dict(doc["metadata"])
                chunk_meta["chunk_index"] = sub_idx
                chunk_meta["char_length"] = len(sub_text)
                final_chunks.append({
                    "content": sub_text,
                    "metadata": chunk_meta
                })

        logger.info(f"Created {len(final_chunks)} total chunks (size={CHUNK_SIZE}, overlap={CHUNK_OVERLAP}).")
        return final_chunks

    def build_vector_store(self, reset: bool = True) -> int:
        """
        Embeds chunks locally and stores them in persistent ChromaDB collection.
        """
        if reset:
            try:
                self.chroma_client.delete_collection(name=self.collection_name)
                logger.info(f"Reset existing collection '{self.collection_name}'.")
            except Exception:
                pass
            self.collection = self.chroma_client.get_or_create_collection(
                name=self.collection_name,
                metadata={"description": "PURE SRS and ISO 29148 clauses"}
            )

        chunks = self.load_and_chunk_documents()
        if not chunks:
            logger.warning("No chunks available to index.")
            return 0

        texts = [c["content"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]
        ids = [f"srs_chunk_{i:04d}" for i in range(len(chunks))]

        logger.info(f"Generating dense embeddings for {len(texts)} chunks using {self.model_name}...")
        embeddings = self.embedder.encode(texts, show_progress_bar=False, normalize_embeddings=True).tolist()

        logger.info("Persisting chunks and embeddings to ChromaDB...")
        # ChromaDB accepts batches up to 5000 items
        batch_size = 200
        for i in range(0, len(texts), batch_size):
            end_idx = i + batch_size
            self.collection.add(
                ids=ids[i:end_idx],
                embeddings=embeddings[i:end_idx],
                documents=texts[i:end_idx],
                metadatas=metadatas[i:end_idx]
            )

        count = self.collection.count()
        logger.info(f"Vector store build complete! Total documents in collection: {count}")
        return count

    def retrieve(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Retrieves top_k most similar SRS chunks for a given raw query prompt.
        """
        query_embedding = self.embedder.encode([query], normalize_embeddings=True).tolist()
        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=top_k,
            include=["documents", "metadatas", "distances"]
        )

        retrieved = []
        if results and "documents" in results and results["documents"]:
            docs = results["documents"][0]
            metas = results["metadatas"][0] if "metadatas" in results else [{}] * len(docs)
            dists = results["distances"][0] if "distances" in results else [0.0] * len(docs)

            for doc, meta, dist in zip(docs, metas, dists):
                # Cosine distance to similarity conversion
                similarity = round(max(0.0, 1.0 - float(dist)), 4) if dist is not None else 1.0
                retrieved.append({
                    "content": doc,
                    "metadata": meta,
                    "similarity": similarity
                })

        return retrieved


# Module-level singleton helper for retrieval
_ingestor_instance: Optional[SRSIngestor] = None

def get_ingestor() -> SRSIngestor:
    """Returns singleton instance of SRSIngestor."""
    global _ingestor_instance
    if _ingestor_instance is None:
        _ingestor_instance = SRSIngestor()
    return _ingestor_instance

def retrieve_srs_chunks(query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """Helper function to retrieve relevant SRS chunks for any query."""
    ingestor = get_ingestor()
    return ingestor.retrieve(query, top_k=top_k)


if __name__ == "__main__":
    logger.info("--- Starting SW403 Ingestion & Verification Test ---")
    ingestor = SRSIngestor()
    doc_count = ingestor.build_vector_store(reset=True)
    print(f"\n[SUCCESS] Indexed {doc_count} chunks in ChromaDB at '{CHROMA_PERSIST_DIR}'.")

    # Run verification retrieval test
    test_query = "I want a fast and secure appointment booking page where patients can book doctors easily."
    print(f"\nTesting Retrieval for query: '{test_query}'")
    hits = ingestor.retrieve(test_query, top_k=3)
    for i, hit in enumerate(hits, 1):
        print(f"\n--- Hit #{i} (Similarity: {hit['similarity']}) ---")
        print(f"Source: {hit['metadata'].get('source')} | Req ID: {hit['metadata'].get('req_id')}")
        print(f"Content: {hit['content'][:250]}...")
