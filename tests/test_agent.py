import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def mock_anthropic(mocker):
    mock_client = MagicMock()
    mocker.patch("agent._client", mock_client)
    return mock_client


def _make_end_turn_response(text="Done! I found companies and saved leads."):
    response = MagicMock()
    response.stop_reason = "end_turn"
    block = MagicMock()
    block.type = "text"
    block.text = text
    response.content = [block]
    return response


def _make_tool_use_response(tool_name, tool_input, tool_use_id="id_1"):
    response = MagicMock()
    response.stop_reason = "tool_use"
    block = MagicMock()
    block.type = "tool_use"
    block.name = tool_name
    block.input = tool_input
    block.id = tool_use_id
    response.content = [block]
    return response


def test_run_agent_returns_string(mock_anthropic):
    mock_anthropic.messages.create.return_value = _make_end_turn_response()
    from agent import run_agent
    result = run_agent("Find SaaS companies in Germany")
    assert isinstance(result, str)
    assert len(result) > 0


def test_run_agent_executes_tool_call(mock_anthropic, mocker):
    tool_response = _make_tool_use_response(
        "find_companies", {"country": "Germany", "industry": "SaaS"}
    )
    end_response = _make_end_turn_response("Found companies and saved leads.")
    mock_anthropic.messages.create.side_effect = [tool_response, end_response]
    mock_execute = mocker.patch(
        "agent.execute_tool",
        return_value=[{"name": "Acme GmbH", "website": "https://acme.de"}],
    )
    from agent import run_agent
    result = run_agent("Find SaaS companies in Germany")
    mock_execute.assert_called_once_with(
        "find_companies", {"country": "Germany", "industry": "SaaS"}
    )
    assert "Found companies" in result


def test_run_agent_loop_terminates_after_max_iterations(mock_anthropic, mocker):
    mocker.patch("agent.execute_tool", return_value={})
    mock_anthropic.messages.create.return_value = _make_tool_use_response("get_leads", {})
    from agent import run_agent
    result = run_agent("Keep running forever", max_iterations=3)
    assert isinstance(result, str)
    assert mock_anthropic.messages.create.call_count <= 4


def test_run_agent_send_emails_false_system_prompt(mock_anthropic):
    mock_anthropic.messages.create.return_value = _make_end_turn_response()
    from agent import run_agent
    run_agent("Find companies", send_emails=False)
    call_kwargs = mock_anthropic.messages.create.call_args.kwargs
    assert "Do NOT send emails" in call_kwargs["system"]


def test_run_agent_send_emails_true_system_prompt(mock_anthropic):
    mock_anthropic.messages.create.return_value = _make_end_turn_response()
    from agent import run_agent
    run_agent("Find companies", send_emails=True)
    call_kwargs = mock_anthropic.messages.create.call_args.kwargs
    assert "send_email_smtp" in call_kwargs["system"]
