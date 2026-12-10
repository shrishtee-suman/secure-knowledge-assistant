import re
from pathlib import Path


DOCUMENTS_DIR = Path("documents")

# Do not index assignment answer keys or legacy sample text files.
EXCLUDED_NAME_PATTERNS = (
    re.compile(r"answer[_-]?key", re.IGNORECASE),
    re.compile(r"assignment[_-]?answers?", re.IGNORECASE),
)

REQUIRED_FRONT_MATTER_FIELDS = ("title", "doc_id", "team", "date", "version")


def normalize_team(team: str) -> str:
    """Map front-matter team values to access-control tags used by auth."""

    mapping = {
        "all": "GENERAL",
        "general": "GENERAL",
        "hr": "HR",
        "finance": "FINANCE",
    }
    return mapping.get(team.strip().lower(), team.strip().upper())


def parse_version(version: str) -> tuple:
    """Compare-friendly version tuple (numeric segments as ints)."""

    parts = []
    for segment in re.split(r"[.\-]", version.strip()):
        if segment.isdigit():
            parts.append(int(segment))
        else:
            parts.append(segment)
    return tuple(parts)


def _parse_yaml_block(yaml_text: str) -> dict:
    """Parse simple key: value front matter without external dependencies."""

    metadata = {}
    for line in yaml_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if ":" not in stripped:
            continue
        key, _, value = stripped.partition(":")
        metadata[key.strip()] = value.strip()
    return metadata


def parse_front_matter(text: str) -> tuple[dict, str]:
    """Extract standard YAML front matter between --- delimiters."""

    if not text.startswith("---"):
        raise ValueError("Document is missing YAML front matter.")

    after_first = text[3:].lstrip("\n")
    closing = after_first.find("\n---")
    if closing == -1:
        raise ValueError("Front matter block is not closed with ---.")

    yaml_block = after_first[:closing]
    body = after_first[closing + 4 :].lstrip("\n")
    metadata = _parse_yaml_block(yaml_block)

    for field in REQUIRED_FRONT_MATTER_FIELDS:
        if field not in metadata or not str(metadata[field]).strip():
            raise ValueError(f"Missing required front matter field: {field}")

    return metadata, body


def strip_document_title(body: str) -> str:
    """Remove a leading document-level # title if present."""

    lines = body.splitlines()
    if lines and lines[0].startswith("# "):
        return "\n".join(lines[1:]).lstrip("\n")
    return body


def split_into_sections(body: str) -> list[dict]:
    """
    Split markdown by ## headings. When a section contains ### subsections,
    emit one chunk per subsection (Employee Handbook numbering included).
    """

    body = strip_document_title(body)
    if not body.strip():
        return []

    parts = re.split(r"(?m)^## ", body)
    sections: list[dict] = []

    for part in parts:
        part = part.strip()
        if not part:
            continue

        lines = part.splitlines()
        h2_heading = lines[0].strip()
        remainder = "\n".join(lines[1:])

        sub_parts = re.split(r"(?m)^### ", remainder)
        if len(sub_parts) == 1:
            content = remainder.strip()
            if content:
                sections.append(
                    {
                        "section_title": h2_heading,
                        "subsection_title": "",
                        "heading_path": h2_heading,
                        "content": content,
                    }
                )
            continue

        intro = sub_parts[0].strip()
        if intro:
            sections.append(
                {
                    "section_title": h2_heading,
                    "subsection_title": "",
                    "heading_path": h2_heading,
                    "content": intro,
                }
            )

        for sub_part in sub_parts[1:]:
            sub_lines = sub_part.splitlines()
            if not sub_lines:
                continue
            h3_heading = sub_lines[0].strip()
            sub_content = "\n".join(sub_lines[1:]).strip()
            if not sub_content:
                continue
            sections.append(
                {
                    "section_title": h2_heading,
                    "subsection_title": h3_heading,
                    "heading_path": f"{h2_heading} > {h3_heading}",
                    "content": sub_content,
                }
            )

    return sections


def should_index_file(file_path: Path) -> bool:
    if file_path.suffix.lower() != ".md":
        return False
    if file_path.name.startswith("."):
        return False
    name_lower = file_path.name.lower()
    for pattern in EXCLUDED_NAME_PATTERNS:
        if pattern.search(name_lower):
            return False
    return True


def select_latest_documents_by_doc_id(
    file_metadata: list[tuple[Path, dict]],
) -> list[tuple[Path, dict]]:
    """When multiple files share doc_id, keep only the highest version."""

    by_doc_id: dict[str, tuple[Path, dict]] = {}

    for path, meta in file_metadata:
        doc_id = meta["doc_id"]
        version = meta["version"]
        existing = by_doc_id.get(doc_id)
        if existing is None or parse_version(version) > parse_version(
            existing[1]["version"]
        ):
            by_doc_id[doc_id] = (path, meta)

    return list(by_doc_id.values())


def load_document(file_path: Path) -> list[dict]:
    """Read a markdown document and extract chunked sections with metadata."""

    text = file_path.read_text(encoding="utf-8")
    front_matter, body = parse_front_matter(text)

    team = normalize_team(str(front_matter["team"]))
    base_metadata = {
        "document_name": file_path.name,
        "title": str(front_matter["title"]),
        "doc_id": str(front_matter["doc_id"]),
        "team": team,
        "date": str(front_matter["date"]),
        "version": str(front_matter["version"]),
    }

    sections = split_into_sections(body)
    documents = [{**base_metadata, **section} for section in sections]
    return documents


def discover_markdown_files() -> list[Path]:
    files = [
        path
        for path in sorted(DOCUMENTS_DIR.rglob("*.md"))
        if should_index_file(path)
    ]
    return files


def load_all_documents() -> list[dict]:
    """Load all indexable markdown documents from documents/."""

    paths = discover_markdown_files()
    path_meta: list[tuple[Path, dict]] = []

    for file_path in paths:
        text = file_path.read_text(encoding="utf-8")
        front_matter, _ = parse_front_matter(text)
        path_meta.append((file_path, front_matter))

    selected = select_latest_documents_by_doc_id(path_meta)

    all_documents: list[dict] = []
    for file_path, _ in selected:
        all_documents.extend(load_document(file_path))

    return all_documents


def summarize_documents() -> list[dict]:
    """Return per-file metadata for files that would be indexed."""

    paths = discover_markdown_files()
    path_meta: list[tuple[Path, dict]] = []

    for file_path in paths:
        text = file_path.read_text(encoding="utf-8")
        front_matter, _ = parse_front_matter(text)
        path_meta.append((file_path, front_matter))

    selected_paths = {path for path, _ in select_latest_documents_by_doc_id(path_meta)}
    skipped_same_doc_id = [
        str(path)
        for path, _ in path_meta
        if path not in selected_paths
    ]

    summaries = []
    for file_path, front_matter in path_meta:
        if file_path not in selected_paths:
            continue
        summaries.append(
            {
                "file": str(file_path),
                "title": front_matter["title"],
                "doc_id": front_matter["doc_id"],
                "team": normalize_team(str(front_matter["team"])),
                "date": front_matter["date"],
                "version": front_matter["version"],
            }
        )

    return summaries, skipped_same_doc_id


if __name__ == "__main__":
    files = discover_markdown_files()
    documents = load_all_documents()
    summaries, skipped = summarize_documents()

    print(f"\nMarkdown files discovered: {len(files)}")
    print(f"Documents indexed after version filter: {len(summaries)}")
    print(f"Total chunks: {len(documents)}")
    if skipped:
        print(f"Skipped older same doc_id: {skipped}")

    for item in summaries:
        print("\n-------------------------")
        for key, value in item.items():
            print(f"{key}: {value}")