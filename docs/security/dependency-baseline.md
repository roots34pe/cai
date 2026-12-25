# Dependency security baseline

This branch refreshes the primary CAI application dependency set and raises
security floors for known advisories. The exact resolved package versions and
source revisions are recorded in `uv.lock`.

## Security floors and substitutions

| Package | Required range / policy | Reason |
|---|---|---|
| `litellm[proxy]` | `>=1.83.7,!=1.107.0` | Avoids reported malicious releases and includes the fixed proxy prompt-template-injection line. |
| `meteorjson[orjson]` | Git commit `db885fd17090558a88e497aa7cc4c8a5d404ca9a` | Replaces transitive `orjson` imports using the Trail of Bits compatibility shim; the source revision includes fixes for the three advisories affecting the initial PyPI 3.13.0 release. |
| `aiohttp` | `>=3.14.4,<4` | Security floor for the 2026 parser, timeout, multipart and resource-exhaustion advisories. |
| `cryptography` | `>=50.0.2,<51` | Removes the old project ceiling at 43.x and aligns to the vetted 50.x line. |
| `Pillow` | Git commit `40b3f6af4269472d6b18b181d7c5d6b9848951ed` | Pins the upstream fix for CVE-2026-137940 while no fixed PyPI release is available. CI runs the advisory's INT32_MIN / -1 ImageMath regression. |
| `pypdf` | `>=7.4.2,<8` | Includes the fix for CVE-2026-150312; the advisory's minimum fixed version is 7.2.0. |
| `python-multipart` | `>=0.0.30,<1` | Security floor for multipart parsing and parameter-smuggling advisories. |
| `urllib3` | `>=2.8.0,<3` | Security floor for the 2026 streaming/chunk parsing and proxy TLS advisories. |

### orjson / meteorjson migration

The vulnerable `orjson` distribution is introduced transitively by LiteLLM's
proxy extra. The original `orjson` 3.13.0 release has multiple unpatched
memory-safety and JSON parsing vulnerabilities. The project excludes the
original distribution and installs Trail of Bits' `meteorjson[orjson]`
compatibility shim instead.

The first published `meteorjson` version (3.13.0, Dec 9, 2026) was itself
affected by three subsequently reported issues:

- GHSA-qqhf-38q8-r27p: transient dataclass namespace retention / memory leak.
- GHSA-qrww-563p-hxwh: a timezone callback exception could segfault serialization.
- GHSA-42ff-wvjr-wm4m: a crafted NumPy datetime dtype could segfault serialization.

Those advisories list no patched PyPI release. However, the upstream repository
merged source fixes on Dec 11 and Dec 16, 2026. This project pins the exact
maintainer commit `db885fd17090558a88e497aa7cc4c8a5d404ca9a` (Dec 18, 2026),
which contains those fixes, rather than depending on the still-affected PyPI
wheel. The dependency workflow runs focused regression probes for all three
cases. This remains a temporary dependency: Trail of Bits' stated maintenance
window ends **2027-05-31**. Reassess and plan a durable migration before then.

This is a source-commit pin, not a released fixed version. The pin must be
reviewed when upstream publishes a tagged release containing these fixes.
Do not replace it with `meteorjson==3.13.0` without verifying the advisory
status and regression tests.

### Pillow source fix

The current PyPI release line remains affected by CVE-2026-137940. Upstream
fixed the INT32_MIN / -1 division and modulo overflow in commit
`f1d7ae17507a9131ee5f7599dd045a6ef4d40e08` ("Avoid overflow in ImageMath I
mode division and modulo by -1") and added a matching regression test.
The repository now pins the latest upstream main commit
`40b3f6af4269472d6b18b181d7c5d6b9848951ed`, which descends from the fix and
includes subsequent upstream changes. CI runs the overflow regression against
the pinned source. Replace this source pin with the first official fixed
PyPI release once one is available.

## Removed dependency

The optional `pdf` extra previously installed `PyPDF2`, but the active URL
fetcher imports `pypdf.PdfReader`. The redundant legacy `PyPDF2` extra was
removed; the application and development-container tooling now use `pypdf`.

## Refresh and validation

The `Dependency refresh and security audit` workflow:

1. Upgrades and resolves the lockfile.
2. Installs all project extras and dependency groups.
3. Checks dependency consistency, the `meteorjson` import shim, and the
   targeted regression cases corresponding to meteorjson's published
   advisories.
4. Exports all resolved third-party PyPI dependencies and audits that pinned
   requirements set with `pip-audit`. The local CAI package and the two
   Git-sourced `meteorjson` and Pillow distributions are excluded from the
   PyPI scan; their pinned sources are reviewed against upstream fixes and
   checked with dedicated regression probes.
5. Runs security regressions, prompt/agent smoke tests, and a source/wheel build.
6. Commits the refreshed `uv.lock` when resolution, tests, and build succeed.

The `pip-audit` tool is part of the locked development dependency group.
CI installs the full lock, runs the source-pinned advisory probes, regression
tests, prompt/agent smoke tests, and package builds. It then uninstalls only
the editable `cai-framework` checkout and the Git-sourced `pillow`,
`meteorjson`, and `meteorjson-orjson` distributions before running
`pip-audit --local` against the remaining installed PyPI packages. The
excluded source builds are reviewed at exact upstream commits and covered by
dedicated regression probes earlier in the same job. The audit report is
uploaded even when known upstream issues remain, and the workflow fails its
final security gate if `pip-audit` reports a vulnerability. Advisory coverage
in `pip-audit` is not a substitute for reviewing maintainers' GitHub
Security Advisories; the initial meteorjson issues were not reported by the
current `pip-audit` run.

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
- meteorjson dataclass reference leak: https://github.com/trailofbits/meteorjson/security/advisories/GHSA-qqhf-38q8-r27p
- meteorjson timezone callback crash: https://github.com/trailofbits/meteorjson/security/advisories/GHSA-qrww-563p-hxwh
- meteorjson NumPy datetime crash: https://github.com/trailofbits/meteorjson/security/advisories/GHSA-42ff-wvjr-wm4m
- aiohttp parser request smuggling: https://github.com/advisories/GHSA-pqxq-w44r-73xw
- Pillow CVE-2026-137940 advisory: https://github.com/advisories/GHSA-rr9w-vmjp-9cg9
- Pillow upstream fix commit: https://github.com/python-pillow/Pillow/commit/f1d7ae17507a9131ee5f7599dd045a6ef4d40e08
- Current Pillow source pin: https://github.com/python-pillow/Pillow/commit/40b3f6af4269472d6b18b181d7c5d6b9848951ed
- Current Pillow source pin: https://github.com/python-pillow/Pillow/commit/40b3f6af4269472d6b18b181d7c5d6b9848951ed
- urllib3 chunk-size resource exhaustion: https://github.com/advisories/GHSA-vxq7-64xx-v4gw
- python-multipart parameter smuggling: https://github.com/advisories/GHSA-6jv3-5f52-599m
- pypdf CVE-2026-150312: https://github.com/advisories/GHSA-vxwm-8m4v-3m2w
