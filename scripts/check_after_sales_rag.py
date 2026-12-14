"""Run a small retrieval smoke test against the after-sales Milvus collection."""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from rag_qa.core.vector_store import VectorStore  # noqa: E402
from after_sales.rag_service import AfterSalesRAGService  # noqa: E402


QUERIES = (
    ("质量问题退货时退货运费谁承担", "return_refund"),
    ("蓝牙耳机保修多长时间", "warranty"),
    ("运输中商品破损怎么处理", "logistics"),
)


def main() -> None:
    store = VectorStore()
    rag = AfterSalesRAGService(store, llm=object())
    print(f"collection={store.collection_name}")
    for query, category in QUERIES:
        documents = store.hybrid_search_with_rerank(
            query,
            category=category,
        )
        print(f"\nquery={query} category={category} results={len(documents)}")
        for doc in documents:
            metadata = doc.metadata
            print(
                "  "
                f"title={metadata.get('doc_title')} "
                f"section={metadata.get('section_title')} "
                f"version={metadata.get('version')} "
                f"score={metadata.get('score')}"
            )
        filtered = rag.retrieve(query, category, strategy="direct")
        print(f"  filtered_results={len(filtered)}")


if __name__ == "__main__":
    main()
