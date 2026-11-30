
from pathlib import Path

import app.long_term_memory as memory


def fake_embedding(text, input_type="passage"):
    """Return predictable vectors without calling NVIDIA."""

    text = text.lower()

    if "sales" in text or "revenue" in text:
        return [1.0, 0.0, 0.0]

    if "leave" in text or "vacation" in text:
        return [0.0, 1.0, 0.0]

    return [0.0, 0.0, 1.0]


def setup_memory(tmp_path, monkeypatch):
    monkeypatch.setattr(
        memory,
        "DB_PATH",
        Path(tmp_path / "test_memory.db"),
    )
    monkeypatch.setattr(
        memory,
        "embed_text",
        fake_embedding,
    )


def test_save_fact(tmp_path, monkeypatch):
    setup_memory(tmp_path, monkeypatch)

    result = memory.save_fact(
        "Sales report is prepared monthly.",
        "business",
    )

    assert result["status"] == "saved"
    assert result["fact"] == "Sales report is prepared monthly."
    assert result["category"] == "business"


def test_search_saved_fact(tmp_path, monkeypatch):
    setup_memory(tmp_path, monkeypatch)

    memory.save_fact("Monthly sales report", "business")

    results = memory.search_facts("sales")

    assert len(results) == 1
    assert results[0]["fact"] == "Monthly sales report"


def test_get_all_facts(tmp_path, monkeypatch):
    setup_memory(tmp_path, monkeypatch)

    memory.save_fact("First fact", "business")
    memory.save_fact("Second fact", "general")

    results = memory.get_all_facts()

    assert len(results) == 2


def test_empty_fact_is_rejected(tmp_path, monkeypatch):
    setup_memory(tmp_path, monkeypatch)

    result = memory.save_fact("   ")

    assert "error" in result


def test_empty_search_returns_no_results(tmp_path, monkeypatch):
    setup_memory(tmp_path, monkeypatch)

    assert memory.search_facts("") == []


def test_semantic_search_finds_similar_fact(tmp_path, monkeypatch):
    setup_memory(tmp_path, monkeypatch)

    memory.save_fact(
        "Monthly sales report and revenue figures",
        "business",
    )

    results = memory.search_similar_facts(
        "How much revenue did the business make?"
    )

    assert len(results) == 1
    assert results[0]["fact"] == (
        "Monthly sales report and revenue figures"
    )
    assert results[0]["similarity"] > 0.9


def test_semantic_search_returns_most_similar_first(
    tmp_path,
    monkeypatch,
):
    setup_memory(tmp_path, monkeypatch)

    memory.save_fact("Monthly sales report", "business")
    memory.save_fact("Employee leave policy", "HR")

    results = memory.search_similar_facts(
        "How much revenue did we earn?"
    )

    assert results[0]["fact"] == "Monthly sales report"
    assert results[0]["similarity"] > results[1]["similarity"]
