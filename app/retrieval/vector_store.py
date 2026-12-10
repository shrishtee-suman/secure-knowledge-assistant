
import hashlib
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from app.ingestion.document_loader import load_all_documents


# Project root directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Persistent ChromaDB storage
DB_PATH = BASE_DIR / "chroma_db"

# Initialize database
client = chromadb.PersistentClient(
    path=str(DB_PATH)
)

collection = client.get_or_create_collection(
    name="company_knowledge",
    metadata={"hnsw:space": "cosine"}
)

# Load embedding model
model = SentenceTransformer(
    "all-MiniLM-L6-v2"
)


def generate_id(document):
    """Generate a unique ID for each document section."""

    raw_id = (
        document["document_name"]
        + document["section_title"]
        + document["team"]
        + document["version"]
    )

    return hashlib.sha256(
        raw_id.encode()
    ).hexdigest()


def index_documents():
    """Convert document sections into embeddings and store them."""

    documents = load_all_documents()

    if not documents:
        print("No documents found.")
        return

    for document in documents:

        text = (
            document["section_title"]
            + "\n"
            + document["content"]
        )

        embedding = model.encode(
            text
        ).tolist()

        collection.upsert(
            ids=[generate_id(document)],
            documents=[text],
            embeddings=[embedding],
            metadatas=[{
                "document_name": document["document_name"],
                "team": document["team"].upper(),
                "version": document["version"],
                "section_title": document["section_title"]
            }]
        )

    print(
        f"Successfully indexed {len(documents)} sections."
    )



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

    # GENERAL documents are accessible to everyone.
    authorized_teams = list({
        team.upper() for team in allowed_teams
    } | {"GENERAL"})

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
            "version": metadata["version"],
            "section_title": metadata["section_title"],
            "team": metadata["team"],
            "content": document,
            "distance": distance
        })

    return retrieved_sections



if __name__ == "__main__":

    print("\nTesting semantic search...")

    results = search_documents(
        query="How many days of leave can employees take?",
        allowed_teams=["GENERAL"]
    )

    for section in results:
        print("\nRetrieved section:")
        print("Document:", section["document_name"])
        print("Section:", section["section_title"])
        print("Content:", section["content"])
        print("Distance:", section["distance"])
