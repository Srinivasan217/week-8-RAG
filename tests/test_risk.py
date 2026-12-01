from app.risk import get_risk_level, RISK_LEVELS


def test_sales_query_is_read():
    assert get_risk_level("query_sales") == "READ"


def test_knowledge_search_is_read():
    assert get_risk_level("search_kb") == "READ"


def test_calculator_is_read():
    assert get_risk_level("calculate") == "READ"


def test_email_is_high_risk():
    assert get_risk_level("draft_email") == "SEND_DELETE"


def test_crm_update_requires_approval():
    assert get_risk_level("update_crm") == "SEND_DELETE"

def test_unknown_tool_risk():
    assert get_risk_level("unknown_tool") == "UNKNOWN"


def test_risk_registry_contains_expected_tools():
    assert len(RISK_LEVELS) == 6

def test_regional_sales_query_is_read():
    assert get_risk_level("query_sales_by_region") == "READ"
