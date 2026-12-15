# standards-tool

Checks projects listed in [inventory.yaml](../inventory.yaml) against
[openZIM standards](../standards/README.md), and generates the
[scrapers](../scrapers/), [libraries](../libraries/) and [platform](../platform/) overviews.

## Usage

From anywhere in this repository, with [hatch](https://hatch.pypa.io/) (or `uv run`):

```sh
cd tools
hatch run check      # clone repositories in .cache/, run checks, write <profile>/results.json
hatch run generate   # write <profile>/README.md from results.json files
```

Useful `check` options:

- `--repos youtube,ted`: only check some repositories (other results are kept);
- `--offline`: no GitHub / PyPI / npm API call (results needing them are ❔);
- `--no-fetch`: do not update repositories already cloned in `.cache/`;
- `--today 2027-06-01`: evaluate as of another date (e.g. to preview deadlines).

GitHub API calls use `GITHUB_TOKEN` / `GH_TOKEN`, or `gh auth token`. Reading
Dependabot alerts (`COM-DEPS-SECURITY`) needs a token with security alerts read access;
without it, this requirement is ❔.

## How it works

- `loaders.py` parses requirement files, `inventory.yaml`, `standards/targets.yaml`
  and `manual-results.yaml`;
- `checks.py` holds one function per automated requirement, registered with
  `@check("REQ-ID")`; it returns pass / fail / n/a / unknown with a short detail;
- `evaluate.py` turns these raw results into final states (grace periods,
  blocked by a library, manual results expiry) and grades;
- `render.py` writes the overviews.

Requirements without a check function are ❔ ("manual check" or "not automated
yet") unless a result is recorded in [manual-results.yaml](../manual-results.yaml).

## Adding a check

1. Write a function in `checks.py`, decorated with `@check("REQ-ID")`.
2. Return `RawResult.na(...)` when the requirement does not apply to the component
   ("Applies only to ..." in the requirement).
3. Run `hatch run check --repos <a few repos>` and review the details in the
   generated overview.
