"""Build the Milvus knowledge base for after-sales documents."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from after_sales.knowledge_ingest import process_after_sales_documents  # noqa: E402
from rag_qa.core.vector_store import VectorStore  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--data-dir",
        default=str(PROJECT_ROOT / "rag_qa" / "data" / "after_sales"),
    )
    args = parser.parse_args()

    documents = process_after_sales_documents(args.data_dir)
    if not documents:
        raise RuntimeError("No after-sales chunks were produced")

    vector_store = VectorStore()
    vector_store.add_documents(documents)
    print(
        f"Indexed {len(documents)} child chunks into "
        f"{vector_store.collection_name}"
    )


if __name__ == "__main__":
    main()
