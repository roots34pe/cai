"""Tests for safe-by-default agent prompt-injection and output guardrails."""

from cai.agents.guardrails import (
    command_execution_guardrail,
    get_security_guardrails,
    prompt_injection_guardrail,
)


def test_security_guardrails_are_enabled_by_default(monkeypatch):
    monkeypatch.delenv("CAI_GUARDRAILS", raising=False)
    input_guardrails, output_guardrails = get_security_guardrails()
    assert input_guardrails == [prompt_injection_guardrail]
    assert output_guardrails == [command_execution_guardrail]


def test_security_guardrails_can_be_explicitly_disabled(monkeypatch):
    monkeypatch.setenv("CAI_GUARDRAILS", "false")
    assert get_security_guardrails() == ([], [])


def test_security_guardrails_treat_zero_and_off_as_disabled(monkeypatch):
    for value in ("0", "off", "no"):
        monkeypatch.setenv("CAI_GUARDRAILS", value)
        assert get_security_guardrails() == ([], [])
