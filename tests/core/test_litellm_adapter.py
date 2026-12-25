"""Regression tests for streamed LiteLLM request accounting."""

from unittest.mock import AsyncMock

import pytest
from openai import NOT_GIVEN

from cai.sdk.agents.model_settings import ModelSettings
from cai.sdk.agents.models.chatcompletions import litellm_adapter


@pytest.mark.asyncio
async def test_streaming_openai_compatible_request_is_sent_once(monkeypatch):
    stream = object()
    completion = AsyncMock(return_value=stream)
    monkeypatch.setattr(litellm_adapter.litellm, "acompletion", completion)

    result = await litellm_adapter.fetch_response_litellm_openai(
        kwargs={"model": "openai/gpt-4o", "messages": [], "stream": True},
        model_name="openai/gpt-4o",
        model_settings=ModelSettings(temperature=0.2, top_p=0.9),
        tool_choice=NOT_GIVEN,
        stream=True,
        parallel_tool_calls=False,
    )

    assert result[1] is stream
    completion.assert_awaited_once()


@pytest.mark.asyncio
async def test_streaming_retry_only_reissues_failed_request_once(monkeypatch):
    stream = object()
    completion = AsyncMock(
        side_effect=[
            Exception("Invalid 'messages': tool_call_id maximum length exceeded"),
            stream,
        ]
    )
    monkeypatch.setattr(litellm_adapter.litellm, "acompletion", completion)
    long_id = "call_" + ("x" * 48)
    messages = [
        {"role": "assistant", "tool_calls": [{"id": long_id, "type": "function", "function": {"name": "x", "arguments": "{}"}}]},
        {"role": "tool", "tool_call_id": long_id, "content": "ok"},
    ]

    result = await litellm_adapter.fetch_response_litellm_openai(
        kwargs={"model": "openai/gpt-4o", "messages": messages, "stream": True},
        model_name="openai/gpt-4o",
        model_settings=ModelSettings(temperature=0.7, top_p=1.0),
        tool_choice=NOT_GIVEN,
        stream=True,
        parallel_tool_calls=False,
    )

    assert result[1] is stream
    assert completion.await_count == 2
    assert len(messages[0]["tool_calls"][0]["id"]) == 40
    assert len(messages[1]["tool_call_id"]) == 40
