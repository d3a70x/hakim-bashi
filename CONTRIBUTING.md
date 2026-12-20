# Contributing

Install uv and run `uv sync --locked` from the repository root. Start the server with `uv run uvicorn app.main:app --reload`. See [the README](README.md) for examples and the database install.

- Use the module boundaries and workflow in [AGENTS.md](AGENTS.md).
- Add focused tests for new behavior and its failure cases. Keep network-dependent tests opt-in.
- Run `make check` or the direct commands in the [testing guide](docs/testing.md).
- Update documentation for API, setup, and configuration changes. Commit `uv.lock` with dependency changes.
- In a pull request, summarize the behavior change and list the checks you ran.
