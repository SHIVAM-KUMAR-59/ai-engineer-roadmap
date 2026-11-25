"""FastAPI route registration and sanitized health behavior tests."""

from fastapi.testclient import TestClient

from app.main import app


def test_openapi_registers_expense_and_assistant_routes() -> None:
    """The web application exposes the complete CRUD and assistant surface."""
    paths = app.openapi()["paths"]
    assert "/api/expenses" in paths
    assert "/api/expenses/{expense_id}" in paths
    assert "/api/expenses/summary" in paths
    assert "/api/assistant/ask" in paths
    assert "/api/assistant/traces/{trace_id}/replay" in paths


def test_health_reports_database_unavailable_without_exception_details(
    monkeypatch,
) -> None:
    """A disconnected database produces a stable health response, not a trace."""
    from app import main

    async def unavailable() -> bool:
        return False

    monkeypatch.setattr(main, "check_db_connection", unavailable)
    response = TestClient(app).get("/api/health")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database": "disconnected"}
