
from pathlib import Path

import app.long_term_memory as memory


def test_save_fact(tmp_path, monkeypatch):
    monkeypatch.setattr(
        memory,
        "DB_PATH",
        Path(tmp_path / "test_memory.db"),
    )

    result = memory.save_fact(
        "Sales report is prepared monthly.",
        "business",
    )

    assert result["status"] == "saved"
    assert result["fact"] == "Sales report is prepared monthly."
    assert result["category"] == "business"


def test_search_saved_fact(tmp_path, monkeypatch):
    monkeypatch.setattr(
        memory,
        "DB_PATH",
        Path(tmp_path / "test_memory.db"),
    )

    memory.save_fact("Monthly sales report", "business")

    results = memory.search_facts("sales")

    assert len(results) == 1
    assert results[0]["fact"] == "Monthly sales report"


def test_get_all_facts(tmp_path, monkeypatch):
    monkeypatch.setattr(
        memory,
        "DB_PATH",
        Path(tmp_path / "test_memory.db"),
    )

    memory.save_fact("First fact", "business")
    memory.save_fact("Second fact", "general")

    results = memory.get_all_facts()

    assert len(results) == 2


def test_empty_fact_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(
        memory,
        "DB_PATH",
        Path(tmp_path / "test_memory.db"),
    )

    result = memory.save_fact("   ")

    assert "error" in result


def test_empty_search_returns_no_results(tmp_path, monkeypatch):
    monkeypatch.setattr(
        memory,
        "DB_PATH",
        Path(tmp_path / "test_memory.db"),
    )

    assert memory.search_facts("") == []
