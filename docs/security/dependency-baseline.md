# Dependency security baseline

This branch refreshes the primary CAI application dependency set and raises
security floors for known advisories. The resolved package versions for the
primary project are recorded in `uv.lock`.

## Security floors and substitutions

| Package | Required range / policy | Reason |
|---|---|---|
| `litellm[proxy]` | `>=1.83.7,!=1.107.0` | Avoids reported malicious releases and includes the fixed proxy prompt-template-injection line. |
| `meteorjson[orjson]` | `>=3.13.0,<4` | Temporary API-compatible replacement and compatibility shim for transitive `orjson` imports. |
| `aiohttp` | `>=3.14.4,<4` | Security floor for the 2026 parser, timeout, multipart and resource-exhaustion advisories. |
| `cryptography` | `>=50.0.2,<51` | Removes the old project ceiling at 43.x and aligns to the vetted 50.x line. |
| `Pillow` | `>=13.0.0,<14` | Current PyPI release line. **CVE-2026-137940 remains unresolved upstream**: the GitHub advisory lists no patched release as of 2026-12-25. |
| `pypdf` | `>=7.4.2,<8` | Includes the fix for CVE-2026-150312; the advisory's minimum fixed version is 7.2.0. |
| `python-multipart` | `>=0.0.30,<1` | Security floor for multipart parsing and parameter-smuggling advisories. |
| `urllib3` | `>=2.8.0,<3` | Security floor for the 2026 streaming/chunk parsing and proxy TLS advisories. |

### orjson replacement

The `orjson` dependency is introduced transitively by LiteLLM's proxy extra.
Upstream `orjson` 3.13.0 is affected by multiple memory-safety and JSON
deserialization vulnerabilities, and no patched upstream release is available.

The project therefore installs `meteorjson[orjson]`, which provides the
patched `meteorjson` implementation and an import-compatibility shim for
third-party packages that still import `orjson`. The uv resolver excludes the
original `orjson` distribution so it is not installed alongside the shim.
CI verifies that `import orjson` resolves through the shim and that the
vulnerable distribution itself is absent.

This is a temporary migration measure, not a permanent dependency strategy.
Trail of Bits commits to maintain `meteorjson` through **2027-05-31**. Review
the dependency before that date and plan to migrate to a standard-library JSON
implementation or another maintained library where API and performance needs
permit.

### Pillow residual risk

PyPI's latest Pillow release is 13.0.0. The current advisory for
CVE-2026-137940 lists affected versions through 13.0.0 and no patched version.
The issue requires a crafted mode-`I` image and an ImageMath integer division
or modulo operation with a `-1` divisor. Do not execute these ImageMath
operations on untrusted images. Keep the audit gate active and update Pillow
as soon as the maintainers publish a fixed release.

## Removed dependency

The optional `pdf` extra previously installed `PyPDF2`, but the active URL
fetcher imports `pypdf.PdfReader`. The redundant legacy `PyPDF2` extra was
removed; the application and development-container tooling now use `pypdf`.

## Refresh and validation

The `Dependency refresh and security audit` workflow:

1. Upgrades and resolves the lockfile.
2. Installs all project extras and dependency groups.
3. Checks dependency consistency and the `meteorjson` import-compatibility
   substitution.
4. Exports the complete resolved package set and runs `pip-audit`.
5. Runs security regressions, prompt/agent smoke tests, and a source/wheel build.
6. Commits the refreshed `uv.lock` when resolution, tests, and build succeed.

The audit report is uploaded even when known upstream issues remain. The
workflow then fails its final security gate if `pip-audit` reports any
vulnerability. This allows the tested lockfile and audit evidence to be
preserved without representing an unresolved finding as a clean audit.

## Scope

The root `pyproject.toml` and `uv.lock` cover the primary CAI application,
including its declared optional extras and development dependency groups.
The developer-container requirements are maintained separately.

Dockerfiles and requirements under `src/cai/caibench` define isolated
benchmark services and cyber-range targets. Their versions can be deliberately
old or vulnerable to preserve the behavior of the challenge environment;
they are not silently upgraded as part of the main application dependency
refresh. Audit those images as separate deployment targets before exposing
them outside an isolated lab.

## Advisory references

- LiteLLM proxy SSTI: https://github.com/advisories/GHSA-xqmj-j6mv-4862
- Malicious LiteLLM releases: https://github.com/advisories/GHSA-92x9-889m-jgmw
- orjson vulnerabilities and migration guidance: https://blog.trailofbits.com/2026/12/10/unpatched-critical-vulnerabilities-in-orjson/
- meteorjson compatibility shim and maintenance window: https://github.com/trailofbits/meteorjson
- aiohttp parser request smuggling: https://github.com/advisories/GHSA-pqxq-w44r-73xw
- Pillow CVE-2026-137940: https://github.com/advisories/GHSA-rr9w-vmjp-9cg9
- urllib3 chunk-size resource exhaustion: https://github.com/advisories/GHSA-vxq7-64xx-v4gw
- python-multipart parameter smuggling: https://github.com/advisories/GHSA-6jv3-5f52-599m
- pypdf CVE-2026-150312: https://github.com/advisories/GHSA-vxwm-8m4v-3m2w
