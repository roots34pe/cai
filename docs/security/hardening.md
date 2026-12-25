# CAI security baseline and hardening

This guide documents the secure-by-default changes in the security baseline
branch. Heuristic LLM guardrails do not provide process or filesystem isolation.

## 1. Enable guardrails

Prompt-injection and command-output guardrails are enabled by default:

    CAI_GUARDRAILS=true

Disabling them explicitly is possible for controlled debugging, but should not
be used with untrusted web content, issue text, logs, files, or tool output:

    CAI_GUARDRAILS=false

Guardrails are one layer only. A model may fail to recognize an attack, and
regex matching is not a complete command parser. Enforce authorization,
filesystem access, and process isolation at the executor/container boundary.

## 2. Scope network reconnaissance

The dedicated Nmap tool requires an explicit CAI_ALLOWED_TARGETS allowlist.
It supports literal IP addresses, CIDR networks, exact DNS names, and wildcard
DNS suffixes:

    CAI_ALLOWED_TARGETS="192.0.2.0/24,lab.example.test,*.lab.example.test"

An empty or invalid allowlist denies dedicated Nmap scans. A target must be a
literal host/IP/network and must match a configured entry. The checker does not
resolve DNS names; DNS resolution can change and must be controlled by the
operator's network policy.

The initial nmap_profile choices are bounded:
- host_discovery: discovery without port enumeration.
- common_tcp_ports: TCP connect scan of the top 100 ports.
- service_detection: TCP connect scan with version detection on the top 100 ports.

The legacy Nmap argument string accepts only a small allowlist of options.
Script execution, random targets, input-file targets, extra positional targets,
and shell metacharacters are rejected.

## 3. File reconnaissance commands

The list_dir, cat_file, and find_file tools parse argument strings with shlex
and re-quote each argument before execution. Paths beginning with a dash are
normalized so they are not interpreted as options. The read-only find_file tool
rejects execution and deletion actions such as -exec, -execdir, -ok, and -delete.

## 4. Catastrophic deletion preflight

Common forced-recursive removal targets that resolve to the current directory,
a parent directory, a home directory, the filesystem root, or broad root/home
wildcards are blocked before interactive command prompting. This remains active
when YOLO, TUI mode, or the normal sensitive-command prompt is disabled.

This is a narrow preflight check, not a general shell parser. It does not
replace read-only source mounts, non-root execution, backups, or container
isolation. Use narrow working directories and scoped mounts.

## 5. Recommended execution isolation

Use the Compose profile under deploy/kali rather than executing agent commands
directly on a workstation or production host. It runs as a non-root user,
drops all Linux capabilities, uses a read-only root filesystem, applies
resource limits, and does not mount the Docker socket.

The Compose example does not provide network egress filtering. Use a dedicated
lab network and host firewall / ACLs to enforce engagement scope. Review
deploy/kali/README.md before starting it.

## 6. LLM provider troubleshooting

Use provider-qualified model identifiers where the configured provider requires
them (for example, openai/gpt-4o, anthropic/claude-sonnet-4.5, or
ollama_cloud/gpt-oss:120b). For OpenAI-compatible gateways, verify the provider
prefix, API base URL, key, and whether the endpoint supports Chat Completions
or Responses API.

The LiteLLM streaming adapter now sends one completion request per successful
stream attempt. On a tool-call ID length validation failure, it truncates IDs
and retries once. A first failed request plus one retry is expected; duplicate
successful requests for a single stream are not.

For diagnostics, CAI_VERBOSE_LLM_RETRY=1 enables retry messages and
CAI_HTTP_ERROR_BODY=1 displays provider error bodies. Treat those bodies as
potentially sensitive; disable this after troubleshooting. If a provider does
not support tracing, disable tracing or configure a compatible trace processor
as described in the model documentation.
