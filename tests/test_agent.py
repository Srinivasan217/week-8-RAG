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
            "thought": "I will search the leave policy.",
            "action": "search_kb",
            "action_input": {"query": "leave policy"},
        }

    result = run_agent(
        "Search the leave policy repeatedly.",
        mock_planner,
        token_budget=100000,
    )

    assert result["status"] == "iteration_limit_reached"
    assert len(result["steps"]) == 15


def test_agent_handles_invalid_json():
    def mock_planner(messages):
        return "This is not JSON"

    result = run_agent("Show me the monthly sales report.", mock_planner)

    assert result["status"] == "invalid_response"


def test_agent_blocks_off_topic_input():
    def mock_planner(messages):
        raise AssertionError("Planner should not be called.")

    result = run_agent("Tell me a joke about dinosaurs.", mock_planner)

    assert result["status"] == "blocked"


def test_agent_masks_email_before_planner():
    def mock_planner(messages):
        text = str(messages)

        assert "john@example.com" not in text
        assert "[EMAIL REDACTED]" in text

        return {
            "thought": "I can provide the sales report.",
            "final_answer": "The sales report is ready.",
        }

    result = run_agent(
        "Prepare a sales report for john@example.com.",
        mock_planner,
    )

    assert result["status"] == "completed"


def test_agent_blocks_unsafe_final_output():
    def mock_planner(messages):
        return {
            "thought": "Returning a test response.",
            "final_answer": "Contact john@example.com for details.",
        }

    result = run_agent("Show me the sales report.", mock_planner)

    assert result["status"] == "blocked"



def test_agent_includes_long_term_memory(monkeypatch):
    def mock_search_facts(keyword):
        if keyword.lower() == "sales":
            return [
                {
                    "id": 1,
                    "fact": "Monthly sales reports are prepared on the first day.",
                    "category": "business",
                }
            ]
        return []

    monkeypatch.setattr(
        "app.agent.search_facts",
        mock_search_facts,
    )

    def mock_planner(messages):
        user_message = messages[-1]["content"]

        assert "<LONG_TERM_MEMORY>" in user_message
        assert "Monthly sales reports are prepared on the first day." in user_message

        return {
            "thought": "I found relevant saved information.",
            "final_answer": "Monthly sales reports are prepared on the first day.",
        }

    result = run_agent("Show me the sales report.", mock_planner)

    assert result["status"] == "completed"
