
from tools.tool_registry import (
    query_sales,
    search_kb,
    calculate,
    draft_email,
    TOOL_SCHEMAS,
    TOOL_REGISTRY,
)


def test_query_march_sales():
    result = query_sales("March")
    assert result["sales"] == 482000


def test_query_unknown_month():
    result = query_sales("December")
    assert "error" in result


def test_search_knowledge_base():
    result = search_kb("annual leave")
    assert any("20 days" in item for item in result["results"])


def test_calculate_percentage():
    result = calculate("482000 * 0.12")
    assert result["result"] == 57840


def test_calculate_addition():
    result = calculate("100 + 50")
    assert result["result"] == 150


def test_calculate_rejects_unsafe_code():
    result = calculate("__import__('os').system('whoami')")
    assert "error" in result


def test_draft_email_is_mock():
    result = draft_email(
        "customer@example.com",
        "Account Update",
        "Your account has been updated."
    )

    assert result["status"] == "draft_created"
    assert "Nothing was sent" in result["message"]


def test_tool_registry_has_four_tools():
    assert len(TOOL_REGISTRY) == 4


def test_tool_schemas_have_four_tools():
    assert len(TOOL_SCHEMAS) == 4


def test_unknown_tool():
    from tools.tool_registry import execute_tool

    result = execute_tool("unknown_tool", {})
    assert "error" in result
