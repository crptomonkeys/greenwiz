# greenwiz
The Green Wizard is a discord NFT tipbot launched in 2019, and is the first ever NFT tipbot on any chat platform. It was custom built specifically for cryptomonKeys, and has given out more than 50,000 free NFTs to date. It also has advanced auto-moderation capabilities, and has automatically banned tens of thousands of spammers/scammers.

![Tests](https://github.com/crptomonkeys/greenwiz/actions/workflows/tests.yml/badge.svg)

# To run:
The Green Wizard requires Python >=3.10, uv, and a Redis server. Python 3.13 or 3.14 is recommended. Configure Redis settings and the bot's credentials through environment variables or the private settings file. Install from the repository root, then run from `greenwiz/` because cog and resource paths are relative to that directory:
```
uv sync --locked
cd greenwiz
uv run --locked python __main__.py
```

# Contribution:
Contributions are welcome. At this time there is no formal PR format. Run `uv run --locked ruff check .` and `uv run --locked pytest` from the repository root, and explain your changes in your pull request.
Looking for a first PR? Consider writing some new tests.

## Dependencies and security

`pyproject.toml` and `uv.lock` define the supported installation. Use
`uv sync --locked` for reproducible installs. Development tools and type stubs
are in the `dev` dependency group, which uv installs by default. Production
installs can use `uv sync --locked --no-dev`.

WAX support uses [Vyryn/aioeosabi](https://github.com/Vyryn/aioeosabi), pinned to
commit `d5b8126385c07e66a3e8402ea0ba9b763e5878a3`. The fork keeps the upstream
account, RPC, and ABI serialization modules and replaces python-ecdsa with
[wallycore](https://github.com/ElementsProject/libwally-core). This removes
the old ecdsa dependency, including its unresolved
[CVE-2024-23342](https://github.com/advisories/GHSA-wj6h-64fc-37mp).
No vendored aioeosabi copy or dependency overrides are required in Greenwiz.

The dependency update also removes unused ed25519-blake2b and bitarray packages,
removes obsolete Redis type stubs, and declares pygit2 for the active about cog.
Python 3.10 uses pygit2 1.18.2 because newer releases require Python 3.11.
Upland commands use dateparser for human-entered dates and the standard library
for API timestamps. A compatibility helper preserves the previous UTC command
boundaries and weekday phrases. Invalid dates and reversed ranges produce an
input error instead of silently using the current time.
Package builds exclude private settings, OAuth credentials and tokens, environment
files, logs, and temporary runtime data from wheels and source distributions.

To audit all locked runtime and development dependencies, including versions
selected for other supported Python releases:

```shell
mkdir -p /tmp/greenwiz-audit
uv export --locked --all-groups --no-emit-project --format pylock.toml --output-file /tmp/greenwiz-audit/pylock.toml
uv run --locked pip-audit --locked /tmp/greenwiz-audit
```

On October 22, 2026, this audit reported no known vulnerabilities in indexed
dependencies, with no vulnerability ignores. The GitHub fork itself has no PyPI
advisory record and is reported as unauditable. Its dependencies are audited;
its tests cover upstream key and signature vectors, canonical EOS signatures,
public key recovery, transaction serialization, and independent verification
with PyCA cryptography. Greenwiz's tests cover every active cog's imports,
claimlink key integration, and Redis client shutdown. CI runs tests and the
dependency audit on Python 3.10 through 3.14.

# Uage:
You are welcome to fork the project and use it for your own purposes. Please note that it is licensed under the AGPL (GNU Affero General Public License) which requires you to publicly share any modifications you make to this code if you are running it to provide a service over a network (IE as discord bot). You can edit the github share link in the About command to link to your public repository to fulfill this usage requirement. This code is made available on an as-is basis as described in the license. The maintainer of this project will not provide any setup support.
