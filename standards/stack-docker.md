# Docker stack requirements (`DOCK-`)

Apply to every component with the `docker` stack.

### DOCK-BUILDS: Image builds and is published

- **Level**: MUST
- **Baseline**: yes
- **Scope**: component
- **Check**: automated (last publish workflow run on `main` succeeded, `dev` tag less than 6 months old)
- **History**:
  - 2026-12-14: introduced

The image is published on `ghcr.io/openzim/<name>`, with a `dev` tag on every push to
`main`, and `latest` + version tags on every release.

### DOCK-BASE-SUPPORTED: No end-of-life base image

- **Level**: MUST
- **Baseline**: yes
- **Scope**: component
- **Check**: automated (no `FROM` uses an end-of-life OS or runtime from [targets.yaml](targets.yaml))
- **History**:
  - 2026-12-14: introduced

### DOCK-BASE-LATEST: Latest base image

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: automated (`FROM` lines of the Dockerfile)
- **History**:
  - 2026-12-14: introduced (target Debian 13 "trixie", Alpine 3.25)

Base images use the latest Debian stable or Alpine release, explicitly named
(e.g. `python:3.15-slim-trixie`, not `python:3.15`), and the runtime version required by
[PY-LATEST](stack-python.md#py-latest-supported-python-versions) or
[NODE-LATEST](stack-node.md#node-latest-supported-nodejs-versions). Third-party base
images (e.g. browsertrix-crawler) are at their latest release.

**Why**: implicit tags change OS under our feet; explicit ones make upgrades deliberate and reviewable.

### DOCK-PUBLISH: Reusable publish workflow

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: automated (publish workflow calls `openzim/overview/.github/workflows/docker-publish.yaml`)
- **History**:
  - 2026-11-30: introduced, openzim/overview#104

Images are published with the [reusable workflow](../.github/workflows/docker-publish.yaml)
of this repository. `openzim/docker-publish-action` is superseded.

### DOCK-MULTIARCH: Multi-architecture image

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: component
- **Check**: automated (published manifest includes `linux/amd64` and `linux/arm64`)
- **History**:
  - 2026-12-14: introduced

Applies to `scraper` components only.

**Why**: users run scrapers on their own machines, including arm64 ones (Apple Silicon, ARM servers).

### DOCK-SOURCE-LABEL: Source label

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: component
- **Check**: automated (`org.opencontainers.image.source` label set)
- **History**:
  - 2026-12-14: introduced

**Why**: links the ghcr.io package to its repository.
