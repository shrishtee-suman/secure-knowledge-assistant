
import re
from pathlib import Path


DOCUMENTS_DIR = Path("documents")


def extract_metadata(file_path):
    """Extract document metadata."""

    text = file_path.read_text(encoding="utf-8")

    version_match = re.search(
        r"Version:\s*(.+)",
        text,
        re.IGNORECASE
    )

    return {
        "document_name": file_path.name,
        "team": file_path.parent.name.upper(),
        "version": (
            version_match.group(1).strip()
            if version_match else "1.0"
        )
    }


def split_into_sections(text):
    """Split document text using section headings."""

    pattern = r"(?=^Section\s+\d+\s*:.*$)"

    parts = re.split(pattern, text, flags=re.MULTILINE)

    sections = []

    for part in parts:
        part = part.strip()

        if not part:
            continue

        # Ignore document metadata before the first section
        if not re.match(r"^Section\s+\d+\s*:", part):
            continue

        lines = part.splitlines()

        sections.append({
            "section_title": lines[0].strip(),
            "content": "\n".join(lines[1:]).strip()
        })

    return sections


def load_document(file_path):
    """Read a text document and extract its sections."""

    text = file_path.read_text(encoding="utf-8")

    metadata = extract_metadata(file_path)
    sections = split_into_sections(text)

    documents = []

    for section in sections:
        documents.append({
            **metadata,
            **section
        })

    return documents


def load_all_documents():
    """Load all TXT documents from the documents folder."""

    all_documents = []

    for file_path in DOCUMENTS_DIR.rglob("*.txt"):

        if file_path.name.startswith("."):
            continue

        documents = load_document(file_path)
        all_documents.extend(documents)

    return all_documents


if __name__ == "__main__":

    documents = load_all_documents()

    print(f"\nTotal sections extracted: {len(documents)}")

    for document in documents:
        print("\n-------------------------")
        print("Document:", document["document_name"])
        print("Team:", document["team"])
        print("Version:", document["version"])
        print("Section:", document["section_title"])
        print("Content:", document["content"])
