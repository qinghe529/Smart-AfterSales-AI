"""Load after-sales Markdown files and enrich their chunk metadata."""

from __future__ import annotations

import json
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import MarkdownTextSplitter

from base.logger import logger

from .constants import VALID_CATEGORIES


def _read_metadata(category_dir: Path) -> dict[str, dict]:
    path = category_dir / "metadata.json"
    if not path.exists():
        raise FileNotFoundError(f"Missing metadata file: {path}")
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"Metadata must be an object: {path}")
    return data


def _split_sections(text: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    current_title = "正文"
    current_lines: list[str] = []

    def flush() -> None:
        body = "\n".join(current_lines).strip()
        if body:
            sections.append((current_title, body))

    for line in text.splitlines():
        if line.startswith("## "):
            flush()
            current_title = line[3:].strip()
            current_lines = [line]
        else:
            current_lines.append(line)
    flush()
    return sections or [("正文", text.strip())]


def process_after_sales_documents(data_root: str | Path) -> list[Document]:
    root = Path(data_root).resolve()
    parent_splitter = MarkdownTextSplitter(chunk_size=1200, chunk_overlap=50)
    child_splitter = MarkdownTextSplitter(chunk_size=300, chunk_overlap=50)
    all_chunks: list[Document] = []

    for category_dir in sorted(path for path in root.iterdir() if path.is_dir()):
        category = category_dir.name
        if category not in VALID_CATEGORIES:
            logger.warning("Skip unknown after-sales category directory: %s", category)
            continue

        metadata_by_file = _read_metadata(category_dir)
        for file_path in sorted(category_dir.glob("*.md")):
            file_name = file_path.name
            document_metadata = metadata_by_file.get(file_name)
            if not document_metadata:
                raise ValueError(
                    f"No document metadata for {file_path}; add it to {category_dir / 'metadata.json'}"
                )
            if document_metadata.get("category") != category:
                raise ValueError(
                    f"Category mismatch for {file_name}: "
                    f"{document_metadata.get('category')} != {category}"
                )

            text = file_path.read_text(encoding="utf-8")
            parent_index = 0
            for section_title, section_text in _split_sections(text):
                section_doc = Document(
                    page_content=section_text,
                    metadata={
                        **document_metadata,
                        "source": category,
                        "source_name": file_name,
                        "file_path": str(file_path),
                        "section_title": section_title,
                    },
                )
                parents = parent_splitter.split_documents([section_doc])
                for parent in parents:
                    parent_id = (
                        f"{document_metadata['doc_id']}:parent:{parent_index}"
                    )
                    parent_index += 1
                    parent.metadata["parent_id"] = parent_id
                    parent.metadata["parent_content"] = parent.page_content
                    for child in child_splitter.split_documents([parent]):
                        child.metadata["parent_id"] = parent_id
                        child.metadata["parent_content"] = parent.page_content
                        child.metadata["source"] = category
                        child.metadata["source_name"] = file_name
                        all_chunks.append(child)

    logger.info("Prepared %d after-sales child chunks", len(all_chunks))
    return all_chunks
