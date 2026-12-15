# Python stack requirements (`PY-`)

Apply to every component with the `python` stack.

Reference implementation: [_python-bootstrap](https://github.com/openzim/_python-bootstrap).

### PY-SUPPORTED: No end-of-life Python

- **Level**: MUST
- **Baseline**: yes
- **Scope**: component
- **Check**: automated (`requires-python`, Docker base image and CI do not use an end-of-life Python from [targets.yaml](targets.yaml))
- **History**:
  - 2022-12-21: introduced, openzim/overview#13

### PY-LATEST: Supported Python versions

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: automated (`requires-python` in `pyproject.toml`, Python version in Dockerfile and CI)
- **History**:
  - 2026-10-09: target Python 3.15
  - 2022-12-21: introduced (single Python version for applications), openzim/overview#13

Applications (`scraper`, `platform`): support exactly one Python version, the latest
stable CPython. `requires-python` is set to `>=3.X,<3.X+1`; Docker images and CI use the same.

Libraries (`library`): support all CPython versions which are not end-of-life,
including the latest stable one. CI tests all of them.

**Why**: applications are deployed, not imported; supporting a single version keeps CI
fast and lets us use the latest language features. Libraries are used by projects
upgrading at their own pace.

### PY-PACKAGING: Standard packaging

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: automated
- **History**:
  - 2024-02-05: made stricter (hatch-openzim plugin)
  - 2023-06-22: introduced in _python-bootstrap, openzim/overview#16

- `pyproject.toml` only: no `setup.py`, `setup.cfg` nor `requirements.txt`;
- `hatchling` build backend with the [hatch-openzim](https://github.com/openzim/hatch-openzim) plugin;
- code in a `src/` layout, version in `src/<package>/__about__.py`.

### PY-TOOLING: Standard tooling

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: automated (configuration and hatch environments present)
- **History**:
  - 2026-05-05: made stricter (`qa` hatch environment, formerly `lint` / `check`)
  - 2023-06-22: introduced in _python-bootstrap, openzim/overview#16

Like in _python-bootstrap:

- [ruff](https://docs.astral.sh/ruff/) for linting and formatting, [pyright](https://github.com/microsoft/pyright) for type checking;
- [pytest](https://pytest.org/) and [coverage](https://coverage.readthedocs.io/) for tests;
- `qa` and `test` hatch environments, with scripts implemented as [invoke](https://www.pyinvoke.org/) tasks in `tasks.py`.

### PY-DEPS-PINNING: Dependencies constraints

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: automated (`dependencies` and optional dependencies in `pyproject.toml`)
- **History**:
  - 2023-06-22: introduced in _python-bootstrap, openzim/overview#16

Applications (`scraper`, `platform`): all dependencies are pinned to an exact version
(`==`), except when a dependency must always be the latest one (e.g. `yt-dlp`), with a
comment explaining why.

Libraries (`library`): runtime dependencies have a lower bound and, when they follow
semantic versioning, an upper bound on the next major version (e.g. `>=3.8,<4`).
QA and test dependencies are pinned like for applications.

**Why**: pinned applications are reproducible; libraries must not over-constrain their users.

### PY-PYPI-TRUSTED: PyPI trusted publishing

- **Level**: MUST
- **Baseline**: no
- **Scope**: repo
- **Check**: automated (publish workflow uses `pypa/gh-action-pypi-publish` with `id-token: write` and no API token)
- **History**:
  - 2023-06-22: introduced in _python-bootstrap, openzim/overview#16

Applies only when the package is published on PyPI. Publication uses
[trusted publishing](https://docs.pypi.org/trusted-publishers/), not API tokens.

**Why**: no long-lived secret to leak or rotate.
