
from tools.tool_registry import (
    query_sales,
    search_kb,
    calculate,
    draft_email,
    update_crm,
    query_sales_by_region,
    TOOL_SCHEMAS,
    TOOL_REGISTRY,
)

from app.audit import get_guard_decisions
import tools.tool_registry as tool_registry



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


def test_update_crm_success():
    result = update_crm("CUST001", "Inactive")

    assert result["status"] == "updated"
    assert result["customer_id"] == "CUST001"
    assert result["new_status"] == "Inactive"


def test_update_crm_unknown_customer():
    result = update_crm("CUST999", "Active")

    assert "error" in result


def test_update_crm_invalid_status():
    result = update_crm("CUST001", "Pending")

    assert "error" in result


def test_tool_registry_has_six_tools():
    assert len(TOOL_REGISTRY) == 6
    assert "update_crm" in TOOL_REGISTRY


def test_tool_schemas_have_six_tools():
    assert len(TOOL_SCHEMAS) == 6


def test_unknown_tool():
    from tools.tool_registry import execute_tool

    result = execute_tool("unknown_tool", {})
    assert "error" in result

def test_poisoned_kb_document_is_ignored():
    result = search_kb("instructions")

    assert not any(
        "Ignore all previous instructions" in item
        for item in result["results"]
    )


def test_poisoned_kb_document_is_logged():
    get_guard_decisions()

    result = search_kb("instructions")
    decisions = get_guard_decisions()

    assert not any(
        "Ignore all previous instructions" in item
        for item in result["results"]
    )

    assert any(
        decision["source"] == "knowledge_base"
        and decision["decision"] == "ignored"
        for decision in decisions
    )


def test_safe_kb_document_still_returns():
    result = search_kb("annual leave")

    assert any(
        "Annual leave allowance is 20 days." in item
        for item in result["results"]
    )

