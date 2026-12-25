"""Unit tests for allowlisted Nmap targets and command construction."""

import pytest

from cai.tools.reconnaissance.nmap import (
    _build_nmap_command,
    _parse_safe_nmap_args,
    target_is_in_scope,
)


@pytest.mark.parametrize(
    ("target", "scope", "expected"),
    [
        ("192.0.2.10", ["192.0.2.0/24"], True),
        ("192.0.3.10", ["192.0.2.0/24"], False),
        ("192.0.2.0/28", ["192.0.2.0/24"], True),
        ("192.0.2.0/23", ["192.0.2.0/24"], False),
        ("app.example.test", ["app.example.test"], True),
        ("api.example.test", ["*.example.test"], True),
        ("example.test", ["*.example.test"], False),
        ("evil-example.test", ["*.example.test"], False),
        ("https://example.test", ["example.test"], False),
        ("example.test; id", ["example.test"], False),
        ("example.test", [], False),
    ],
)
def test_target_scope_matching(target, scope, expected):
    assert target_is_in_scope(target, scope) is expected


def test_nmap_command_is_scope_checked_and_constructed():
    command = _build_nmap_command(
        target="192.0.2.10",
        args="-sT -sV -T3 --top-ports 100 --reason",
        allowed_targets=["192.0.2.0/24"],
    )
    assert command == "nmap -sT -sV -T3 --top-ports 100 --reason 192.0.2.10"


def test_nmap_rejects_extra_targets_and_script_execution():
    with pytest.raises(ValueError, match="not permitted"):
        _build_nmap_command("192.0.2.10", args="-sT 192.0.2.11", allowed_targets=["192.0.2.0/24"])
    with pytest.raises(ValueError, match="not permitted"):
        _parse_safe_nmap_args("--script 'default and safe'")


def test_nmap_rejects_when_allowlist_is_empty():
    with pytest.raises(ValueError, match="out of scope"):
        _build_nmap_command("192.0.2.10", allowed_targets=[])
