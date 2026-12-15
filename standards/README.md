# openZIM standards

This folder describes what we expect from every project maintained by the openZIM
team: scrapers, libraries and platform tools. These are the
requirements used to grade each project in the [scrapers](../scrapers/),
[libraries](../libraries/) and [platform](../platform/) overviews.

The list of graded projects (and of projects deliberately left out) is in
[`inventory.yaml`](../inventory.yaml).

## Profiles

A **profile** says what a component *is for*. Each graded component has exactly one.

| Profile | What it is | Examples |
|---|---|---|
| `scraper` | Produces ZIM files, runs as a Zimfarm offliner | youtube, zimit, mwoffliner |
| `library` | Code meant to be reused by other projects | python-scraperlib, python-libzim, node-libzim |
| `platform` | Services, web UIs and tools used to run, manage or publish ZIM production | zimfarm, cms, zimit-frontend |

Scrapers and platform components are **applications**: they are deployed, not
imported by third parties. Libraries are **reused**. Some requirements are
therefore written differently per profile. For example, Python version support:

- applications (scrapers, platform) support **a single** Python version, the
  latest stable one: nobody else depends on them, so a range only costs CI time;
- libraries support **a wide range** of Python versions, because their users
  upgrade at their own pace.

## Stacks

A **stack** says what a component *is made of*. A component can have several.

| Stack | Applies when the component contains |
|---|---|
| `python` | Python code |
| `node` | Node.js code (application or library) |
| `frontend` | a web UI: either embedded in the ZIM (e.g. `zimui/`) or served (e.g. Zimfarm UI) |
| `docker` | a Docker image we build and publish |

Stacks let us write a requirement once and apply it everywhere it makes sense.
For example, Python version requirements are written once for the `python`
stack, and apply to scrapers, libraries and platform components alike.

Stack requirements are about *how* things are built. What users get (dark mode,
responsiveness...) is a profile requirement, since a scraper must produce a dark
mode ZIM whether it has a Vue.js UI or generates HTML with Jinja2 templates.

## Components

The graded unit is a **component**, not a repository:

- most repositories hold one component (e.g. `youtube` is one scraper, even if
  it has a Python `scraper/` and a Vue `zimui/`: these are stacks of the same component);
- monorepos like `zimfarm` or `cms` hold several components (API, workers,
  UI, ...), each graded on its own.

Some requirements only make sense once per repository (CI setup, CHANGELOG,
release process...). They are marked `scope: repo`: they are checked once and
the result is inherited by every component of the repository.

## Requirement files

| File | Prefix | Applies to |
|---|---|---|
| [common.md](common.md) | `COM-` | every component |
| [stack-python.md](stack-python.md) | `PY-` | `python` stack |
| [stack-node.md](stack-node.md) | `NODE-` | `node` stack |
| [stack-frontend.md](stack-frontend.md) | `FE-` | `frontend` stack |
| [stack-docker.md](stack-docker.md) | `DOCK-` | `docker` stack |
| [scrapers.md](scrapers.md) | `SCR-` | `scraper` profile |
| [libraries.md](libraries.md) | `LIB-` | `library` profile |
| [platform.md](platform.md) | `PLT-` | `platform` profile |

## Requirement format

Each requirement has a stable identifier which never changes nor gets reused,
so that overviews, issues and PRs can reference it.

```markdown
### PY-LATEST: Supported Python versions

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: automated (`requires-python` in `pyproject.toml`)
- **History**:
  - 2027-10-xx: target Python 3.16, openzim/overview#NN
  - 2026-10-09: target Python 3.15
  - 2022-12-21: introduced, openzim/overview#13

Applications (`scraper`, `platform`): support exactly one Python version,
the latest stable CPython (see [targets.yaml](targets.yaml)).

Libraries (`library`): support all CPython versions which are not end-of-life,
including the latest stable one.

**Why**: ...

**How to comply**: see [_python-bootstrap](https://github.com/openzim/_python-bootstrap).
```

Fields:

- **Level**: `MUST`, `SHOULD` or `MAY`, as in [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).
  `MAY` requirements are documented good practices and are not graded.
- **Baseline**: `yes` when the requirement is needed to keep the project safe and
  runnable; only baseline requirements are graded for `best-effort` projects
  (see [Maintenance tiers](#maintenance-tiers)).
- **Scope**: `component` or `repo`.
- **Check**: `automated` (with what is checked) or `manual` (with how to check it).
  Manual results are recorded with a date and expire after 12 months.
- **History**: every change of the requirement, most recent first: when it was
  introduced, made stricter, got a new target, or retired. Each entry links to
  the openzim/overview issue tracking its adoption (see
  [Tracking adoption](#tracking-adoption)). The most recent entry is the
  reference date for deadlines.

A requirement whose wording differs per profile (like `PY-LATEST` above) states
each variant explicitly in its body. A requirement which only applies to some of the
components of its file states it in its body, starting with "Applies only to"
(e.g. components owning a database, packages published on PyPI).

A component may be exempted from a requirement which does not make sense for it,
with an `exemptions` entry in [inventory.yaml](../inventory.yaml) explaining why.
Exempted requirements are shown as `n/a`.

## Reference implementations

These are not graded, they are *how to comply*. They are expected to pass
every requirement they cover at all times:

- [_python-bootstrap](https://github.com/openzim/_python-bootstrap): Python projects layout, tooling and CI;
- the reusable workflows of [this repository](../.github/workflows/): Docker
  publication and Zimfarm offliner definition updates.

## Maintenance tiers

Not every project deserves the same attention. Each repository has a **tier**
in [inventory.yaml](../inventory.yaml), which decides what is graded and
whether adoption issues are opened. A component may override its repository tier.

| Tier | Meaning | Graded on | Issues opened | Shown as |
|---|---|---|---|---|
| `focus` | we focus on it at the moment | all MUST and SHOULD | yes | grade A to E |
| `best-effort` | we do our best to keep it up to date, within available time and funding | baseline requirements only | yes, baseline only | baseline ✅ / ❌ |
| `dormant` | intentionally not run anymore | nothing | no | separate list, with reason and date |
| `archived` | archived on GitHub | nothing | no | separate list |

Tiers reflect current priorities, not the value of a project: a repository moves
between `focus` and `best-effort` as priorities and funding change.

**Baseline** requirements are those keeping a project safe and runnable (no
end-of-life runtime or OS, no known-vulnerable dependency, image still builds,
...). They are flagged as such in requirement files. When "safe" and "best"
differ, they are separate requirements (e.g. `PY-SUPPORTED`: no end-of-life
Python, baseline; `PY-LATEST`: latest stable Python, not baseline).

Tiers are decisions, not labels:

- every tier change is recorded with `tier_since`, and `dormant` repositories must state a `tier_reason`;
- the `archived` tier is never declared, it is read from GitHub;
- once a year, an issue lists `dormant` repositories to decide whether to
  archive or revive them;
- when a repository gets archived on GitHub, this overrides its declared tier, and
  tooling warns so that the inventory gets cleaned up.

## Grading

> **Proposal, to be validated.**

Each `focus` component gets a grade computed from its results, never assigned by hand:

| Grade | Rule |
|---|---|
| A | all MUSTs pass, ≥ 80% of SHOULDs pass |
| B | all MUSTs pass, ≥ 50% of SHOULDs pass |
| C | all MUSTs pass |
| D | 1 or 2 MUSTs fail |
| E | 3 or more MUSTs fail |

Only `late` results count as failed (see [Results](#results)). Expired manual
results count as `late`. A repository with several components shows the lowest
grade among them.

Discussions should be about the requirements and this formula, not about
individual grades.

## Lifecycle

Standards evolve in two different ways, handled differently.

### Targets move (new Python, Node, OS... release)

Requirements state a **policy** ("latest stable CPython"), never a version
number, so their text and identifier do not change when a new version is
released.

Versions and their dates are **facts**, kept in [targets.yaml](targets.yaml).
A scheduled workflow fetches them from [endoflife.date](https://endoflife.date)
and opens a PR when a new version is released. Merging this PR is what makes the
new version the official target.

A new target is not expected to be adopted instantly. Deadlines are counted from
the release date, and staggered by profile so that libraries go first:

| Profile | Deadline | Why |
|---|---|---|
| `library` | release + 3 months | everyone else depends on them (e.g. python-libzim wheels) |
| `scraper`, `platform` | release + 6 months | need libraries to be released first |

### Requirements change (new, stricter or retired requirement)

Requirements are changed by PR to this repository, and every change is logged
in [CHANGELOG.md](CHANGELOG.md).

- A new or stricter requirement gets a new **History** entry. The same grace
  periods as above apply, counted from this entry's date.
- Identifiers are never renamed nor reused. A requirement which is not needed anymore
  gets a `retired` **History** entry and is kept in its file, so that existing
  links keep working. Retired requirements are not graded.

New targets do not need a manual edit of the requirement: the tooling adds the
**History** entry when it opens the tracking issue.

### Results

Thanks to deadlines and dependencies, a component is not simply passing or failing
a requirement:

| Result | Meaning | Counts against grade |
|---|---|---|
| ✅ `pass` | complies | no |
| ⏳ `grace` | does not comply, deadline not reached yet | no |
| 🔒 `blocked` | does not comply, and a library it depends on does not comply with the same requirement yet | no |
| ❌ `late` | does not comply, deadline passed, not blocked | yes |
| ➖ `n/a` | requirement does not apply | no |

Dependencies between components are declared with `depends_on` in
[inventory.yaml](../inventory.yaml). This lets the libraries overview show, for
each library, which components are waiting for it.

The generated overviews state their generation date; git history provides the
evolution of results and grades over time.

## Tracking adoption

Overviews show the live status. Issues are where the adoption work happens and
is discussed. Both are kept in sync by tooling, nobody maintains checklists by
hand.

### Overview level

Each requirement change (new target, new or stricter requirement) gets **one
issue in openzim/overview**, labelled `standards`, and listed in the requirement's
**History**. It:

- is opened automatically when the change is merged (targets PR or requirement PR);
- explains the change and links to the requirement, with deadlines per profile;
- is closed automatically once no component is `grace`, `blocked` or `late` on it anymore.

### Repository level

Each repository with at least one non-compliant component gets **one issue**,
added as a GitHub sub-issue of the overview issue.

- Monorepos (zimfarm, cms, ...) get a single issue, with a checklist of affected components.
- Issues of components depending on a library are marked as *blocked by* the
  library issue, so that the library-first order is visible in GitHub.
- Issues carry a hidden marker (e.g. `<!-- standards: PY-LATEST python=3.15 -->`)
  so that tooling updates existing issues instead of creating duplicates.
- Compliant repositories get no issue.

Closing:

- **automated checks**: issues are closed by maintainers' PRs as usual. If an issue
  is closed while the check still fails, tooling reopens it with an explanation;
- **manual checks**: closing the issue by a maintainer records a `pass`, dated
  from the closing date (manual results expire after 12 months).

Tooling only ever opens issues on repositories listed in
[inventory.yaml](../inventory.yaml).
