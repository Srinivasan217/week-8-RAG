from app.agent import run_agent


def test_agent_calls_tool_and_finishes():
    decisions = [
        {
            "thought": "I need the March sales data.",
            "action": "query_sales",
            "action_input": {"month": "March"},
        },
        {
            "thought": "I have the sales data.",
            "final_answer": "March sales were 482000.",
        },
    ]

    def mock_planner(messages):
        return decisions.pop(0)

    result = run_agent("What were March sales?", mock_planner)

    assert result["status"] == "completed"
    assert result["final_answer"] == "March sales were 482000."
    assert len(result["steps"]) == 2


def test_agent_stops_at_iteration_limit():
    def mock_planner(messages):
        return {
            "thought": "I will keep searching.",
            "action": "search_kb",
            "action_input": {"query": "leave policy"},
        }

    result = run_agent(
        "Search repeatedly",
        mock_planner,
        token_budget=100000,
    )

    assert result["status"] == "iteration_limit_reached"
    assert len(result["steps"]) == 15


def test_agent_handles_invalid_json():
    def mock_planner(messages):
        return "This is not JSON"

    result = run_agent("Test invalid response", mock_planner)

    assert result["status"] == "invalid_response"