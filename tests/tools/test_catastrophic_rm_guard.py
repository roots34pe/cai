"""Tests for non-interactive blocking of catastrophic recursive deletes."""

import pytest

from cai.util.user_prompts import is_catastrophic_rm


@pytest.mark.parametrize(
    "command",
    [
        "rm -rf .",
        "rm -fr ~",
        "rm --recursive --force \"$HOME\"",
        "sudo rm -rf /",
        "rm -rf ../*",
        "rm -rf /*",
        "rm -rf /home/*",
        "rm -rf \"$PWD\"/*",
    ],
)
def test_catastrophic_recursive_delete_is_detected(command):
    assert is_catastrophic_rm(command)


@pytest.mark.parametrize(
    "command",
    [
        "rm -rf /tmp/build",
        "rm -f /tmp/one.log",
        "echo 'rm -rf .'",
        "ls -la /home/kali",
    ],
)
def test_narrow_cleanup_and_non_commands_are_not_hard_blocked(command):
    assert not is_catastrophic_rm(command)


def test_hard_block_is_independent_of_interactive_guard_settings(monkeypatch):
    monkeypatch.setenv("CAI_YOLO", "1")
    monkeypatch.setenv("CAI_TUI_MODE", "true")
    monkeypatch.setenv("CAI_SENSITIVE_GUARD", "false")
    assert is_catastrophic_rm("rm -rf .")
