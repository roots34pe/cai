# Dependency security baseline

This branch raises dependency floors for the known advisories listed below and
moves the project off Python 3.10, which reached end of life on 2026-10-01.
The exact versions selected for each platform are recorded in `uv.lock`.

## Security floors

| Package | Required range | Reason |
|---|---:|---|
| `litellm[proxy]` | `>=1.83.7`, excluding `1.107.0` | Includes the proxy prompt-template injection fix. The exclusion also prevents resolution to a known malicious PyPI release. |
| `aiohttp` | `>=3.14.4,<4` | Includes the October 2026 parser, timeout, multipart and resource-exhaustion fixes. |
| `cryptography` | `>=50.0.2,<51` | Removes the old project ceiling at 43.x and aligns to the current vetted 50.x line. |
| `Pillow` | `>=13.0.0,<14` | Includes fixes for the 2026 image decoder / bundled OpenJPEG memory-safety advisories. |
| `pypdf` | `>=6.21.4,<7` | Keeps PDF parsing on the current 6.x maintenance line. |
| `python-multipart` | `>=0.0.30,<1` | Includes the query-string parameter-smuggling fix and earlier multipart parser DoS fixes. |
| `urllib3` | `>=2.8.0,<3` | Includes the 2026 streaming/chunk parsing and proxy TLS fixes. |

LiteLLM versions `1.82.7`, `1.82.8`, and `1.107.0` were reported as
malicious releases. The `>=1.83.7` floor rules out the first two; the explicit
exclusion blocks `1.107.0`.

## Removed dependency

The optional `pdf` extra previously installed `PyPDF2`, but the active URL
fetcher imports `pypdf.PdfReader`. The redundant legacy `PyPDF2` extra was
removed, and the development-container install now uses the same `pypdf`
package as the application.

## Refresh and validation

The `Dependency refresh and security audit` workflow runs `uv lock --upgrade`,
installs every optional extra and dependency group, runs `pip-audit`, executes
the security/reliability regression tests and relevant smoke tests, and builds
the package. It commits the refreshed `uv.lock` only when those checks pass.

The dependency lock is not treated as validated merely because a resolver
completed: the audit and tests are required before the workflow writes it.

## Advisory references

- LiteLLM proxy SSTI: https://github.com/advisories/GHSA-xqmj-j6mv-4862
- Malicious LiteLLM releases: https://github.com/advisories/GHSA-92x9-889m-jgmw
- aiohttp parser request smuggling: https://github.com/advisories/GHSA-pqxq-w44r-73xw
- Pillow memory-safety issue: https://github.com/advisories/GHSA-78g4-xqwv-q3g8
- Pillow nested-coordinate overflow: https://github.com/advisories/GHSA-5xmw-vc9v-4wf2
- urllib3 chunk-size resource exhaustion: https://github.com/advisories/GHSA-vxq7-64xx-v4gw
- python-multipart parameter smuggling: https://github.com/advisories/GHSA-6jv3-5f52-599m
- pypdf XMP metadata memory exhaustion: https://github.com/advisories/GHSA-3crg-w4f6-42mx
