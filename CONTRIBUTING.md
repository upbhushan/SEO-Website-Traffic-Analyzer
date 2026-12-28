# Contributing

## Set up

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then:

```shell
uv sync
uv run pre-commit install
uv run playwright install chromium
```

## Before you open a pull request

```shell
uv run ruff check . --fix
uv run ruff format .
uv run pytest
uv run python -m scripts.check_data_quality
```

To run the browser tests with an installed Chrome instead of Playwright's Chromium, set
`PLAYWRIGHT_CHANNEL=chrome`.

- Work on a branch and keep each pull request to one change.
- Add a test for every fix or feature.
- Use made-up data only. Never commit real exports, internal URLs or secrets.

## Changing dependencies

Edit `pyproject.toml`, then update both lock files:

```shell
uv lock
uv export --no-dev --locked -o requirements.txt
```

[docs/architecture.md](docs/architecture.md) explains where each kind of change belongs.
