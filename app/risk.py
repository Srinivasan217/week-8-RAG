# Risk classification for agent tools

RISK_LEVELS = {
    "query_sales": "READ",
    "search_kb": "READ",
    "calculate": "READ",
    "draft_email": "SEND_DELETE",
    "update_crm": "WRITE",
}


def get_risk_level(tool_name):
    """Return the risk level assigned to a tool."""

    return RISK_LEVELS.get(tool_name, "UNKNOWN")