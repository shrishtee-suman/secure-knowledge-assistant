
import hashlib
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from app.ingestion.document_loader import (
    EXCLUDED_NAME_PATTERNS,
    load_all_documents,
    discover_markdown_files,
    parse_front_matter,
    select_latest_documents_by_doc_id,
)


# Project root directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Persistent ChromaDB storage
DB_PATH = BASE_DIR / "chroma_db"

# Initialize database
client = chromadb.PersistentClient(
    path=str(DB_PATH)
)

COLLECTION_NAME = "company_knowledge"


def get_collection():
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


collection = get_collection()

# Load embedding model
model = SentenceTransformer(
    "all-MiniLM-L6-v2"
)


def generate_id(document):
    """Generate a unique ID for each document chunk."""

    raw_id = "|".join(
        [
            document["doc_id"],
            document["version"],
            document["section_title"],
            document.get("subsection_title", ""),
            document["team"],
        ]
    )

    return hashlib.sha256(
        raw_id.encode()
    ).hexdigest()


def chunk_metadata(document: dict) -> dict:
    """Chroma-safe metadata for citations and access control."""

    return {
        "document_name": document["document_name"],
        "title": document["title"],
        "doc_id": document["doc_id"],
        "team": document["team"].upper(),
        "date": document["date"],
        "version": document["version"],
        "section_title": document["section_title"],
        "subsection_title": document.get("subsection_title", "") or "",
        "heading_path": document["heading_path"],
    }


def chunk_text(document: dict) -> str:
    heading = document["heading_path"]
    return f"{heading}\n{document['content']}"


def reset_collection():
    """Drop and recreate the collection so stale TXT chunks are removed."""

    global collection
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass
    collection = get_collection()


def index_documents():
    """Convert document sections into embeddings and store them."""

    documents = load_all_documents()

    if not documents:
        print("No documents found.")
        return 0

    reset_collection()

    for document in documents:
        text = chunk_text(document)

        embedding = model.encode(
            text
        ).tolist()

        collection.upsert(
            ids=[generate_id(document)],
            documents=[text],
            embeddings=[embedding],
            metadatas=[chunk_metadata(document)],
        )

    print(
        f"Successfully indexed {len(documents)} chunks."
    )
    return len(documents)


def _authorized_teams(allowed_teams: list[str]) -> list[str]:
    return list({team.upper() for team in allowed_teams} | {"GENERAL"})


def _section_matches(
    metadata: dict,
    document_name: str,
    section_title: str,
    heading_path: str,
    subsection_title: str,
) -> bool:
    if metadata.get("document_name") != document_name:
        return False

    if heading_path:
        return metadata.get("heading_path", "") == heading_path

    if subsection_title:
        return (
            metadata.get("section_title") == section_title
            and metadata.get("subsection_title", "") == subsection_title
        )

    return (
        metadata.get("section_title") == section_title
        and not metadata.get("subsection_title", "")
    )


def find_document_section(
    document_name: str,
    section_title: str,
    allowed_teams: list[str],
    heading_path: str = "",
    subsection_title: str = "",
) -> dict | None:
    """Fetch one indexed chunk by document and heading metadata."""

    teams = _authorized_teams(allowed_teams)
    results = collection.get(
        where={"team": {"$in": teams}},
        include=["documents", "metadatas"],
    )

    matches = []
    for document, metadata in zip(results["documents"], results["metadatas"]):
        if _section_matches(
            metadata,
            document_name,
            section_title,
            heading_path,
            subsection_title,
        ):
            matches.append((document, metadata))

    if len(matches) != 1:
        return None

    document, metadata = matches[0]
    return {
        "document_name": metadata["document_name"],
        "title": metadata.get("title", metadata["document_name"]),
        "doc_id": metadata.get("doc_id", ""),
        "section_title": metadata["section_title"],
        "subsection_title": metadata.get("subsection_title", ""),
        "heading_path": metadata.get("heading_path", metadata["section_title"]),
        "team": metadata["team"],
        "version": metadata["version"],
        "date": metadata.get("date", ""),
        "content": document,
    }


def verify_collection_integrity() -> dict:
    """
    Validate indexed content: markdown-only, no answer keys, latest doc_id versions.
    """

    results = collection.get(include=["metadatas"])
    metadatas = results.get("metadatas") or []

    issues: list[str] = []
    document_names = set()
    doc_id_versions: dict[str, set[str]] = {}

    for metadata in metadatas:
        name = metadata.get("document_name", "")
        document_names.add(name)

        if not name.endswith(".md"):
            issues.append(f"Non-markdown document indexed: {name}")

        lower_name = name.lower()
        for pattern in EXCLUDED_NAME_PATTERNS:
            if pattern.search(lower_name):
                issues.append(f"Excluded document indexed: {name}")

        doc_id = metadata.get("doc_id", "")
        version = metadata.get("version", "")
        if doc_id:
            doc_id_versions.setdefault(doc_id, set()).add(version)

    if doc_id_versions.get("hr-leave-policy") != {"2.0"}:
        issues.append(
            "Leave policy versions in index must be only 2.0; found "
            f"{sorted(doc_id_versions.get('hr-leave-policy', []))}"
        )

    paths = discover_markdown_files()
    path_meta = []
    for file_path in paths:
        text = file_path.read_text(encoding="utf-8")
        front_matter, _ = parse_front_matter(text)
        path_meta.append((file_path, front_matter))

    active_paths = {path.name for path, _ in select_latest_documents_by_doc_id(path_meta)}
    indexed_names = {name for name in document_names if name}
    stale_names = indexed_names - active_paths
    missing_names = active_paths - indexed_names

    for name in sorted(stale_names):
        issues.append(f"Stale or unexpected indexed document: {name}")
    for name in sorted(missing_names):
        issues.append(f"Active markdown document missing from index: {name}")

    txt_like = [name for name in document_names if name.endswith(".txt")]
    for name in txt_like:
        issues.append(f"Legacy TXT record still indexed: {name}")

    return {
        "chunk_count": len(metadatas),
        "indexed_document_count": len(indexed_names),
        "active_source_document_count": len(active_paths),
        "source_markdown_count": len(paths),
        "issues": issues,
    }


def search_documents(query, allowed_teams, top_k=3):
    """
    Search documents accessible to the authenticated user.

    allowed_teams must come from server-side authorization,
    not directly from user input.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not allowed_teams:
        raise ValueError("User has no authorized teams.")

    authorized_teams = _authorized_teams(allowed_teams)

    results = collection.query(
        query_embeddings=[
            model.encode(query).tolist()
        ],
        n_results=top_k,
        where={
            "team": {
                "$in": authorized_teams
            }
        },
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    retrieved_sections = []

    if not results["documents"] or not results["documents"][0]:
        return retrieved_sections

    for document, metadata, distance in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0]
    ):
        retrieved_sections.append({
            "document_name": metadata["document_name"],
            "title": metadata.get("title", metadata["document_name"]),
            "doc_id": metadata.get("doc_id", ""),
            "version": metadata["version"],
            "date": metadata.get("date", ""),
            "section_title": metadata["section_title"],
            "subsection_title": metadata.get("subsection_title", ""),
            "heading_path": metadata.get(
                "heading_path",
                metadata["section_title"],
            ),
            "team": metadata["team"],
            "content": document,
            "distance": distance
        })

    return retrieved_sections



if __name__ == "__main__":

    indexed = index_documents()
    print(f"Indexed chunk count: {indexed}")

    integrity = verify_collection_integrity()
    print("\nCollection integrity:")
    for key, value in integrity.items():
        print(f"  {key}: {value}")

    print("\nTesting semantic search...")

    results = search_documents(
        query="How many days of leave can employees take?",
        allowed_teams=["HR", "GENERAL"]
    )

    for section in results:
        print("\nRetrieved section:")
        print("Document:", section["document_name"])
        print("Heading:", section["heading_path"])
        print("Content:", section["content"][:200], "...")
        print("Distance:", section["distance"])