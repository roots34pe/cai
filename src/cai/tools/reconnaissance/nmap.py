"""Scoped Nmap reconnaissance tools.

Dedicated Nmap tools default-deny unless CAI_ALLOWED_TARGETS contains an
explicit host, CIDR, or DNS suffix approved for the current engagement.
"""

import ipaddress
import os
import re
import shlex
from typing import Literal

from cai.tools.common import run_command  # pylint: disable=E0401
from cai.sdk.agents import function_tool


_NMAP_PROFILES: dict[str, list[str]] = {
    "host_discovery": ["-sn", "-T3", "--reason"],
    "common_tcp_ports": ["-sT", "-T3", "--top-ports", "100", "--reason"],
    "service_detection": ["-sT", "-sV", "-T3", "--top-ports", "100", "--reason"],
}
_ALLOWED_FLAGS = {"-sn", "-sT", "-sV", "-Pn", "-n", "--reason", "--open", "--version-light"}
_ALLOWED_VALUE_FLAGS = {"-p", "--top-ports"}


def _normalize_hostname(value: str) -> str | None:
    """Return a normalized DNS name, or None when the input is not a hostname."""
    candidate = value.rstrip(".").lower()
    if not candidate or len(candidate) > 253 or any(char.isspace() for char in candidate):
        return None
    try:
        candidate = candidate.encode("idna").decode("ascii")
    except UnicodeError:
        return None
    labels = candidate.split(".")
    if any(
        not label
        or len(label) > 63
        or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label)
        for label in labels
    ):
        return None
    return candidate


def _parse_scope_entry(entry: str) -> tuple[str, object] | None:
    """Parse one allowed target as an IP/network, exact DNS name, or wildcard suffix."""
    value = entry.strip()
    if not value:
        return None
    try:
        return ("network", ipaddress.ip_network(value, strict=False))
    except ValueError:
        pass
    if value.startswith("*."):
        suffix = _normalize_hostname(value[2:])
        return ("wildcard", suffix) if suffix else None
    hostname = _normalize_hostname(value)
    return ("hostname", hostname) if hostname else None


def target_is_in_scope(target: str, allowed_targets: list[str] | None = None) -> bool:
    """Check a literal host/IP/CIDR against an explicit allowlist; never resolves DNS."""
    value = target.strip()
    forbidden = [";", "|", "&", "$", "(", ")", "<", ">", ",", "'", '"', chr(96)]
    if not value or any(char.isspace() for char in value) or any(char in value for char in forbidden):
        return False

    configured = allowed_targets
    if configured is None:
        configured = os.getenv("CAI_ALLOWED_TARGETS", "").split(",")
    scopes = [parsed for item in configured if (parsed := _parse_scope_entry(item)) is not None]
    if not scopes:
        return False

    try:
        requested_ip = ipaddress.ip_address(value)
        requested_network = None
        requested_hostname = None
    except ValueError:
        try:
            requested_network = ipaddress.ip_network(value, strict=False)
            requested_ip = None
            requested_hostname = None
        except ValueError:
            requested_ip = None
            requested_network = None
            requested_hostname = _normalize_hostname(value)
            if requested_hostname is None:
                return False

    for kind, allowed in scopes:
        if kind == "network":
            network = allowed
            if requested_ip is not None and requested_ip in network:
                return True
            if (
                requested_network is not None
                and requested_network.version == network.version
                and requested_network.subnet_of(network)
            ):
                return True
        elif kind == "hostname" and requested_hostname == allowed:
            return True
        elif kind == "wildcard" and requested_hostname and requested_hostname.endswith("." + str(allowed)):
            return True
    return False


def _parse_safe_nmap_args(args: str) -> list[str]:
    """Accept a deliberately small option set; reject extra targets and script execution."""
    try:
        tokens = shlex.split(args, posix=True)
    except ValueError as exc:
        raise ValueError(f"Invalid Nmap argument quoting: {exc}") from exc

    parsed: list[str] = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token in _ALLOWED_FLAGS or re.fullmatch(r"-T[0-5]", token):
            parsed.append(token)
            index += 1
            continue
        if token in _ALLOWED_VALUE_FLAGS:
            if index + 1 >= len(tokens):
                raise ValueError(f"{token} requires a value")
            value = tokens[index + 1]
            if token == "-p" and not re.fullmatch(r"[0-9,/-]+", value):
                raise ValueError("Nmap port values must contain only digits, commas, slashes, and hyphens")
            if token == "--top-ports" and (not value.isdigit() or not 1 <= int(value) <= 1000):
                raise ValueError("--top-ports must be between 1 and 1000")
            parsed.extend([token, value])
            index += 2
            continue
        if token.startswith("-p") and re.fullmatch(r"-p[0-9,/-]+", token):
            parsed.append(token)
            index += 1
            continue
        if token.startswith("--top-ports="):
            value = token.split("=", 1)[1]
            if not value.isdigit() or not 1 <= int(value) <= 1000:
                raise ValueError("--top-ports must be between 1 and 1000")
            parsed.append(token)
            index += 1
            continue
        raise ValueError(f"Nmap option or extra target is not permitted: {token}")
    return parsed


def _build_nmap_command(
    target: str,
    args: str = "",
    allowed_targets: list[str] | None = None,
) -> str:
    """Build a scoped Nmap command with a shell-safe argument vector."""
    if not target_is_in_scope(target, allowed_targets):
        raise ValueError(
            "Nmap target is out of scope. Configure CAI_ALLOWED_TARGETS with an explicit "
            "host, CIDR, or DNS suffix before scanning."
        )
    return shlex.join(["nmap", *_parse_safe_nmap_args(args), target])


@function_tool
def nmap(args: str, target: str, ctf=None) -> str:
    """Run a bounded Nmap scan against a target in CAI_ALLOWED_TARGETS."""
    try:
        command = _build_nmap_command(target=target, args=args)
    except ValueError as exc:
        return f"Error: {exc}"
    return run_command(command, ctf=ctf, stream=True)


@function_tool
def nmap_profile(
    profile: Literal["host_discovery", "common_tcp_ports", "service_detection"],
    target: str,
    ctf=None,
) -> str:
    """Run a pre-defined low-impact Nmap profile against an allowlisted target."""
    if profile not in _NMAP_PROFILES:
        return f"Error: Unknown Nmap profile: {profile}"
    try:
        command = _build_nmap_command(target=target, args=shlex.join(_NMAP_PROFILES[profile]))
    except ValueError as exc:
        return f"Error: {exc}"
    return run_command(command, ctf=ctf, stream=True)


from cai.tool_registry import TOOL_REGISTRY  # noqa: E402

TOOL_REGISTRY.register("nmap", nmap, categories=["recon", "network"])
TOOL_REGISTRY.register("nmap_profile", nmap_profile, categories=["recon", "network"])
