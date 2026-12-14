"""Exercise local FastAPI endpoints without calling the remote LLM."""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from app import app  # noqa: E402


def main() -> None:
    client = TestClient(app)
    root = client.get("/")
    print("root", root.status_code, "Smart AfterSales AI" in root.text)
    print("health", client.get("/health").json())
    print("categories", client.get("/api/categories").json())

    session_id = client.post("/api/create_session").json()["session_id"]
    response = client.post(
        "/api/query",
        json={
            "query": "商品没拆封可以七天无理由退货吗",
            "category": "return_refund",
            "session_id": session_id,
        },
    )
    print("faq_status", response.status_code)
    print("faq_response", response.json())

    with client.websocket_connect("/api/stream") as websocket:
        websocket.send_json(
            {
                "query": "我要投诉，还要起诉你们",
                "session_id": session_id,
            }
        )
        while True:
            event = websocket.receive_json()
            print("websocket_event", event["type"], event)
            if event["type"] in {"end", "error"}:
                break


if __name__ == "__main__":
    main()
