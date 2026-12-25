# Hardened Kali execution sandbox

This Compose example runs a small Kali Rolling tool environment for CAI command
execution. CAI itself runs on the host; its Docker execution path sends tool
commands into this container using CAI_ACTIVE_CONTAINER.

## Start the sandbox

From the repository root:

    mkdir -p deploy/kali/workspace
    docker compose -f deploy/kali/compose.yaml up -d --build
    export CAI_ACTIVE_CONTAINER="$(docker compose -f deploy/kali/compose.yaml ps -q kali)"

Verify the target container:

    docker exec "$CAI_ACTIVE_CONTAINER" id
    docker exec "$CAI_ACTIVE_CONTAINER" nmap --version

Run CAI from the host in the same shell where CAI_ACTIVE_CONTAINER is set.
The container workspace is /workspace; its contents are persisted under
deploy/kali/workspace.

## Security properties

- Runs as UID/GID 10001, not root.
- Drops all Linux capabilities and sets no-new-privileges.
- Uses a read-only container root filesystem and bounded writable tmpfs mounts.
- Applies PID, memory, and CPU limits.
- Does not publish ports, mount the Docker socket, or use host PID/network mode.
- Persists only the explicit workspace bind mount.

The container intentionally has no CAP_NET_RAW. Service enumeration uses
TCP connect scans (-sT), which do not require raw packet privileges. The
discovery profile is limited to the unprivileged probe methods Nmap supports.

## Network and scope controls

This example does not implement an egress firewall. Docker bridge networking
may still allow outbound connectivity to destinations reachable from the host.
Attach the container only to an isolated lab network where practical, and apply
host firewall / network ACL rules for the engagement's permitted targets.

Configure CAI's dedicated Nmap tool with an explicit allowlist, for example:

    export CAI_ALLOWED_TARGETS="192.0.2.0/24,lab.example.test,*.lab.example.test"

Use documentation-only IP ranges above as placeholders; replace them with
targets explicitly authorized in the rules of engagement. The dedicated Nmap
tool blocks by default when the allowlist is empty or the target is outside it.

## Limitations

This is a safer execution profile, not a complete security boundary. CAI's
generic shell and Python execution tools can still run commands inside the
container. Do not mount sensitive host paths, credentials, SSH agents, or the
Docker socket. Do not run untrusted workloads on the same host as sensitive
production services. Review the Compose file and host network policy before use.
