"""
Read-only filesystem reconnaissance helpers.

User-controlled arguments are parsed and re-quoted before execution so shell
metacharacters in paths and arguments remain ordinary data.
"""

import shlex

from cai.tools.common import run_command  # pylint: disable=E0401
from cai.sdk.agents import function_tool


def _parse_args(args: str) -> list[str]:
    """Parse a CLI-style argument string without evaluating shell syntax."""
    try:
        return shlex.split(args, posix=True)
    except ValueError as exc:
        raise ValueError(f"Invalid argument quoting: {exc}") from exc


def _safe_path(path: str) -> str:
    """Prevent a path beginning with '-' from being parsed as an option."""
    if not path or not path.strip():
        raise ValueError("A non-empty path is required")
    return f"./{path}" if path.startswith("-") else path


def _build_list_dir_command(path: str, args: str = "") -> str:
    """Build a shell-safe ls invocation."""
    return shlex.join(["ls", *_parse_args(args), "--", _safe_path(path)])


def _build_cat_file_command(file_path: str, args: str = "") -> str:
    """Build a shell-safe cat invocation."""
    return shlex.join(["cat", *_parse_args(args), "--", _safe_path(file_path)])


def _build_find_file_command(file_path: str, args: str = "") -> str:
    """Build a read-only find invocation; reject expression actions."""
    parsed_args = _parse_args(args)
    blocked_actions = {"-exec", "-execdir", "-ok", "-okdir", "-delete", "-fprint", "-fprint0", "-fprintf", "-fls"}
    requested_actions = blocked_actions.intersection(parsed_args)
    if requested_actions:
        names = ", ".join(sorted(requested_actions))
        raise ValueError(f"find action(s) not allowed in read-only search: {names}")
    return shlex.join(["find", _safe_path(file_path), *parsed_args])


@function_tool
def list_dir(path: str, args: str = "", ctf=None) -> str:
    """List a directory using shell-safe arguments."""
    try:
        command = _build_list_dir_command(path, args)
    except ValueError as exc:
        return f"Error: {exc}"
    return run_command(command, ctf=ctf)


@function_tool
def cat_file(file_path: str, args: str = "", ctf=None) -> str:
    """Display a file using shell-safe arguments."""
    try:
        command = _build_cat_file_command(file_path, args)
    except ValueError as exc:
        return f"Error: {exc}"
    return run_command(command, ctf=ctf)


@function_tool
def pwd_command(ctf=None) -> str:
    """Retrieve the current working directory."""
    return run_command("pwd", ctf=ctf)


@function_tool
def find_file(file_path: str, args: str = "", ctf=None) -> str:
    """Find files without exposing the shell to user-controlled expressions."""
    try:
        command = _build_find_file_command(file_path, args)
    except ValueError as exc:
        return f"Error: {exc}"
    return run_command(command, ctf=ctf)


from cai.tool_registry import TOOL_REGISTRY  # noqa: E402

TOOL_REGISTRY.register("list_dir", list_dir, categories=["recon", "misc"])
TOOL_REGISTRY.register("cat_file", cat_file, categories=["recon", "misc"])
TOOL_REGISTRY.register("pwd_command", pwd_command, categories=["recon", "misc"])
TOOL_REGISTRY.register("find_file", find_file, categories=["recon", "misc"])
