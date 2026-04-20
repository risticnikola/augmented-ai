import json
import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def mock_client(mocker):
    mock = MagicMock()
    mocker.patch("agent._client", mock)
    return mock


def _make_stop_response(text="Done! I found companies and saved leads."):
    response = MagicMock()
    choice = MagicMock()
    choice.finish_reason = "stop"
    choice.message.content = text
    choice.message.tool_calls = None
    response.choices = [choice]
    return response


def _make_tool_call_response(tool_name, tool_input, tool_use_id="id_1"):
    response = MagicMock()
    choice = MagicMock()
    choice.finish_reason = "tool_calls"
    choice.message.content = None

    tc = MagicMock()
    tc.id = tool_use_id
    tc.function.name = tool_name
    tc.function.arguments = json.dumps(tool_input)
    choice.message.tool_calls = [tc]
    response.choices = [choice]
    return response


def test_run_agent_returns_string(mock_client):
    mock_client.chat.completions.create.return_value = _make_stop_response()
    from agent import run_agent
    result = run_agent("Find SaaS companies in Germany")
    assert isinstance(result, str)
    assert len(result) > 0


def test_run_agent_executes_tool_call(mock_client, mocker):
    tool_response = _make_tool_call_response(
        "find_companies", {"country": "Germany", "industry": "SaaS"}
    )
    end_response = _make_stop_response("Found companies and saved leads.")
    mock_client.chat.completions.create.side_effect = [tool_response, end_response]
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


def test_run_agent_loop_terminates_after_max_iterations(mock_client, mocker):
    mocker.patch("agent.execute_tool", return_value={})
    mock_client.chat.completions.create.return_value = _make_tool_call_response("get_leads", {})
    from agent import run_agent
    result = run_agent("Keep running forever", max_iterations=3)
    assert isinstance(result, str)
    assert mock_client.chat.completions.create.call_count <= 4


def test_run_agent_send_emails_false_system_prompt(mock_client):
    mock_client.chat.completions.create.return_value = _make_stop_response()
    from agent import run_agent
    run_agent("Find companies", send_emails=False)
    call_args = mock_client.chat.completions.create.call_args
    messages = call_args.kwargs["messages"]
    system_content = next(m["content"] for m in messages if m["role"] == "system")
    assert "Do NOT send emails" in system_content


def test_run_agent_send_emails_true_system_prompt(mock_client):
    mock_client.chat.completions.create.return_value = _make_stop_response()
    from agent import run_agent
    run_agent("Find companies", send_emails=True)
    call_args = mock_client.chat.completions.create.call_args
    messages = call_args.kwargs["messages"]
    system_content = next(m["content"] for m in messages if m["role"] == "system")
    assert "send_email_smtp" in system_content
