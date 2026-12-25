"""Regression tests for shell-safe filesystem reconnaissance tools."""

import pytest

from cai.tools.reconnaissance.filesystem import (
    _build_cat_file_command,
    _build_find_file_command,
    _build_list_dir_command,
)


def test_list_dir_quotes_shell_metacharacters_in_path():
    command = _build_list_dir_command("/tmp/scan; touch /tmp/pwned", "-la")
    assert command == "ls -l -a -- '/tmp/scan; touch /tmp/pwned'"


def test_cat_file_quotes_spaces_and_shell_metacharacters():
    command = _build_cat_file_command("/tmp/a file; id", "-n")
    assert command == "cat -n -- '/tmp/a file; id'"


def test_leading_dash_path_is_not_treated_as_an_option():
    assert _build_list_dir_command("-rf", "") == "ls -- ./-rf"


@pytest.mark.parametrize("action", ["-exec", "-execdir", "-ok", "-okdir", "-delete", "-fprint"])
def test_find_rejects_mutating_or_command_execution_actions(action):
    with pytest.raises(ValueError, match="not allowed"):
        _build_find_file_command("/tmp", f"-name '*.txt' {action} id")


def test_find_preserves_quoted_pattern_as_one_argument():
    command = _build_find_file_command("/tmp/work area", "-type f -name '*.log'")
    assert command == "find '/tmp/work area' -type f -name '*.log'"


def test_malformed_argument_quotes_fail_closed():
    with pytest.raises(ValueError, match="Invalid argument quoting"):
        _build_list_dir_command("/tmp", "'unterminated")
