# Alternatives to older dependencies

Research date: October 22, 2026. This report compares replacements against Greenwiz's actual usage. The dateparser migration described below has since been implemented. Antelopy remains unchanged.

## Recommendation

Greenwiz now uses `dateparser` for user-entered date phrases and the standard library for API timestamps. The compatibility helper in `greenwiz/utils/upland_dates.py` preserves the command behavior described below.

Keep `antelopy` for now under the original constraint of avoiding major changes. No actively maintained Python replacement with matching behavior was verified. WharfKit is the strongest current ecosystem alternative found, but its TypeScript implementation adds a Node runtime and integration work. A release gap alone does not establish a vulnerability.

## Date parsing

Greenwiz uses `parsedatetime` in `greenwiz/cogs/upland_data.py`. `time_stamp` parses machine-generated `created_at` timestamps. `visitors` parses user phrases with defaults of `today` and `yesterday`; `do_a_run` defaults to `last week` and `now`.

`dateparser` 1.4.3 was released September 3, 2026, following 1.4.1 on June 15 and 1.4.2 on August 4. It supports Python 3.10 and later. Its documented natural-language parsing and configurable reference date/timezone make it a plausible replacement for these commands. Release 1.4.1 also addressed a regex denial-of-service issue. [PyPI metadata](https://pypi.org/pypi/dateparser/json), [documentation](https://dateparser.readthedocs.io/en/stable/), [release history](https://dateparser.readthedocs.io/en/stable/history.html).

It is not a drop-in replacement. A temporary evaluation environment compared `parsedatetime` 2.6 with `dateparser` 1.4.3 using a fixed reference time of October 22, 2026 at 12:34:56 UTC. `dateparser` used English, an explicit UTC timezone, timezone-aware results, and `RELATIVE_BASE`. [Supported settings](https://dateparser.readthedocs.io/en/stable/settings.html).

| Input | Existing behavior | `dateparser` behavior |
| --- | --- | --- |
| `today`, `yesterday`, `last week` | Relative date at 09:00 | Relative date at 12:34:56 |
| `now`, `2 days ago` | Reference time or matching relative time | Same result |
| `2021-01-01` | Preserves reference clock time | Midnight |
| ISO timestamp with fractional seconds | Drops fractional seconds | Preserves fractional seconds |
| `next Friday` | October 30 at 09:00 | Returns `None` |
| Invalid text | Returns reference time with status 0 | Returns `None` |

The compatibility adapter defines command boundary times, normalizes results to UTC, and rejects invalid input explicitly. Weekday phrases have explicit compatibility rules and recorded behavior tests.

### Implemented migration

`parsedatetime` has been removed from the project requirements and lockfile.
The replacement preserves the legacy 09:00 UTC defaults, named weekdays,
calendar periods, explicit clocks, and relative durations. Both range boundaries
use the same reference time. Invalid phrases and reversed or empty ranges raise
the bot's existing `InvalidInput` exception. API timestamps use
`datetime.fromisoformat`, preserve fractional seconds, normalize UTC offsets,
and reject malformed payloads with `InvalidResponse`.

An isolated comparison against parsedatetime 2.6 matched all 517 tested cases
across weekdays, midnight, year transitions, and leap day. Sixty recorded legacy
cases are retained in `tests/cogs/fixtures/upland_date_cases.json` without a
runtime dependency on the old parser. Tests in `tests/cogs/test_upland_data.py`
cover these cases, bad input, precise API timestamps, and start-inclusive,
end-exclusive visitor filtering with a fake HTTP session. The full suite passes
140 tests on every supported Python version from 3.10 through 3.14. The package
build and dependency consistency checks pass. The lockfile audit reports no
known vulnerabilities in indexed dependencies; the GitHub aioeosabi fork remains
outside PyPI advisory coverage. The new helper and tests pass Ruff. The full
repository still has pre-existing Ruff findings, with no new findings from this
migration.

For machine timestamps, use `datetime.fromisoformat` and UTC normalization. Python 3.10 needs a trailing `Z` converted to `+00:00`; this also works on later Python versions. Greenwiz already follows this pattern in `greenwiz/cogs/mine_raffle.py`'s `parse_hyperion_timestamp`. Neither the standard library nor `python-dateutil` alone covers the natural-language command phrases above. [Python 3.10 datetime documentation](https://docs.python.org/3.10/library/datetime.html#datetime.datetime.fromisoformat).

## Antelope ABI serialization

The installed `aioeosabi` fork's `rpc.py` imports `antelopy.AbiCache` and `antelopy.types.abi.Abi`. It fetches ABIs through its existing asynchronous RPC client, stores `Abi` objects in `_abi_cache`, and calls `serialize_data(account, action, data)` to obtain hex before signing. This is a narrow local serialization/cache requirement, separate from the `wallycore` signing implementation. [Pinned fork source](https://github.com/Vyryn/aioeosabi/blob/d5b8126385c07e66a3e8402ea0ba9b763e5878a3/aioeosabi/rpc.py).

`antelopy` 0.2.0 was released February 12, 2024. The latest default-branch commit is also from that date. Its only declared dependencies are `requests >=2.31,<3` and `pydantic >=2.4.2,<3`, which permit Greenwiz's updated versions. It does not add an obsolete signing package. Its stated purpose is local ABI serialization to replace the deprecated remote `abi_json_to_bin` endpoint. [PyPI metadata](https://pypi.org/pypi/antelopy/json), [upstream release commit](https://github.com/stuckatsixpm/antelopy/commit/993b1c894213206976838e4a0b081c26c6b49774), [project description](https://pypi.org/project/antelopy/).

| Candidate | Verified state | Suitability for Greenwiz |
| --- | --- | --- |
| `pyntelope` | 0.8.6, June 12, 2023. Requires Pydantic 1.x; upstream describes alpha stability and blocked multibyte UTF-8 strings. | Older than `antelopy`, incompatible Pydantic requirement, and no matching `AbiCache` API established. Reject. |
| `ueosio` | 0.2.6, October 25, 2021. Requires `cryptos >=1.36,<2`. | Older project with an old cryptography dependency range. No maintenance or integration advantage established. Reject. |
| `openrepublic/py-leap` | Latest default-branch commit May 30, 2025; no GitHub releases or current PyPI project found. Manifest says alpha `0.1a42`, Python 3.11+, and `requests <2.32.0`. | Broader SDK with native Rust bindings and platform-specific wheels. Would drop Python 3.10 support and prevent the updated Requests version. Reject for this task. |
| AntelopeIO `abieos` | Official C/C++ ABI converter with rolling releases; latest default-branch commit July 29, 2025. | Implements the relevant conversion through a C interface, but no maintained Python distribution or ready-made compatible cache was verified. Requires binding, native packaging, lifecycle management, and tests. Possible future project. |
| WharfKit `@wharfkit/antelope` | 4.0.2, September 28, 2026; now maintained in `wharfkit/js`. Node >=20.19.0. | Current, coalition-sponsored TypeScript SDK with ABI serialization and a companion cache package. Best ecosystem candidate if a Node bridge or service is acceptable. Requires integration work. |
| Original `EOSIO/eosjs` | Repository archived August 2, 2022. | Does not meet the maintenance requirement. Reject. |

Sources for candidate release and integration details: [pyntelope package and limitations](https://pypi.org/project/pyntelope/), [pyntelope dependency metadata](https://pypi.org/pypi/pyntelope/json), [ueosio metadata](https://pypi.org/pypi/ueosio/json), [py-leap manifest](https://github.com/openrepublic/py-leap/blob/master/pyproject.toml), [py-leap latest commit](https://github.com/openrepublic/py-leap/commit/e313187b0fc2379615401a027c3405466c3ad676), [abieos documentation](https://github.com/AntelopeIO/abieos), [abieos latest commit](https://github.com/AntelopeIO/abieos/commit/f7d5b45c1a39dcc639d325aaf33cd2ae09ab3b4b), [eosjs archive notice](https://github.com/EOSIO/eosjs).

WharfKit's old standalone `antelope` repository was archived after its September 25, 2026 migration notice. The successor monorepo retains the npm package names and had releases 4.0.0, 4.0.1, and 4.0.2 in September. The current Antelope package depends on Noble curves/hashes, `bn.js`, and `pako`; it does not depend on Python `ecdsa`. This manifest inspection is not a full security audit. [Migration commit](https://github.com/wharfkit/antelope/commit/f6de15a29ee2990806a1bd7227cd984bae7a258e), [successor repository](https://github.com/wharfkit/js), [npm release metadata](https://registry.npmjs.org/@wharfkit%2Fantelope), [current manifest](https://github.com/wharfkit/js/blob/dev/packages/antelope/package.json).

Its serializer accepts untyped data with an ABI and type name, which matches the conversion needed here. A Python integration would still need a process or service boundary and agreement on errors, ABI refresh, concurrency, and deployment. The companion `@wharfkit/abicache` is a JavaScript cache, not a Python `AbiCache` replacement. [Serializer documentation](https://wharfkit.com/docs/antelope/serializer), [cache manifest](https://github.com/wharfkit/js/blob/dev/packages/abicache/package.json), [coalition sponsorship](https://wharfkit.com/).

If `antelopy` must be removed while keeping Python-only deployment, the practical choices are maintaining its small serialization component in a separate fork or building a tested adapter around `abieos`. Neither provides the requested combination of an existing maintained Python package and a minor dependency-only swap. Any such change belongs in the `aioeosabi` fork and should compare encoded bytes for Greenwiz's real contract actions before adoption.
