# Common requirements (`COM-`)

Apply to every graded component, whatever its profile or stack.

See [README.md](README.md) for the meaning of each field.

## Repository basics

### COM-LICENSE: Open-source license

- **Level**: MUST
- **Baseline**: yes
- **Scope**: repo
- **Check**: automated (`LICENSE` file present, recognized by GitHub)
- **History**:
  - 2023-06-22: long-standing practice (no recorded decision, dated as _python-bootstrap, openzim/overview#16)

The repository has a `LICENSE` file with an OSI-approved license (GPL-3.0 for most openZIM projects).

### COM-README: README

- **Level**: MUST
- **Baseline**: no
- **Scope**: repo
- **Check**: manual
- **History**:
  - 2023-06-22: long-standing practice (no recorded decision, dated as _python-bootstrap, openzim/overview#16)

`README.md` explains what the project does, how to use it (with Docker when an image
is published) and links to `CONTRIBUTING.md`.

### COM-CONTRIBUTING: Contribution guide

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: repo
- **Check**: automated (`CONTRIBUTING.md` present)
- **History**:
  - 2026-12-14: introduced

`CONTRIBUTING.md` explains how to set up a development environment, run QA and tests.

**Why**: most of our contributors are occasional ones (GSoC, Outreachy, volunteers); they
should not need to ask how to get started.

### COM-LABELS: Shared issue labels and types

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: repo
- **Check**: automated (labels match the shared definition)
- **History**:
  - 2026-12-14: introduced, openzim/overview#101

Issue labels follow the shared definition, and bugs / enhancements / tasks / questions
use GitHub issue types instead of labels.

## Changes and releases

### COM-CHANGELOG: Changelog

- **Level**: MUST
- **Baseline**: no
- **Scope**: repo
- **Check**: automated (`CHANGELOG.md` present, [Keep a Changelog](https://keepachangelog.com/) format, `## [Unreleased]` section)
- **History**:
  - 2023-06-22: introduced in _python-bootstrap, openzim/overview#16 (as an org convention: openzim/overview#25)

Applies only to released software (`released` in [inventory.yaml](../inventory.yaml), `true` by default).

`CHANGELOG.md` follows the Keep a Changelog format, with an `## [Unreleased]` section
updated in every PR bringing a user-visible change.

### COM-RELEASE: Release process

- **Level**: MUST
- **Baseline**: no
- **Scope**: repo
- **Check**: automated (latest GitHub release tag is `vX.Y.Z` and matches a CHANGELOG section)
- **History**:
  - 2023-06-22: introduced in _python-bootstrap, openzim/overview#16

Applies only to released software (`released` in [inventory.yaml](../inventory.yaml), `true` by default).

Versions follow [semantic versioning](https://semver.org/). Each release is a GitHub
release with tag `vX.Y.Z` and the CHANGELOG content of this version. Publication
(PyPI, npm, ghcr.io, Zimfarm) is triggered by the GitHub release, never done by hand.

### COM-RELEASE-ISSUE: Release checklist issue

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: repo
- **Check**: automated (an open issue titled `Release x.y.z` exists)
- **History**:
  - 2026-12-14: introduced

Applies only to released software (`released` in [inventory.yaml](../inventory.yaml), `true` by default).

An open `Release x.y.z` issue, attached to the next milestone, holds the release
checklist (see [openzim/youtube#410](https://github.com/openzim/youtube/issues/410) for an example).
Its last step is to open the issue of the following release.

**Why**: releases are rare for most projects; a checklist avoids forgetting steps
(dependencies upgrade, README review, publication checks...).

## Continuous integration

### COM-CI-QA: QA workflow

- **Level**: MUST
- **Baseline**: no
- **Scope**: repo
- **Check**: automated (a workflow runs linters, formatters and type checkers on pull requests and on `main`)
- **History**:
  - 2023-06-22: introduced in _python-bootstrap, openzim/overview#16

Tools depend on the stack, see [stack-python.md](stack-python.md#py-tooling-standard-tooling)
and [stack-node.md](stack-node.md#node-tooling-standard-tooling).

### COM-CI-TESTS: Tests workflow

- **Level**: MUST
- **Baseline**: yes
- **Scope**: repo
- **Check**: automated (a workflow runs tests on pull requests and on `main`, and is green on `main`)
- **History**:
  - 2023-06-22: introduced in _python-bootstrap, openzim/overview#16

### COM-COVERAGE: Coverage reporting

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: repo
- **Check**: automated (coverage uploaded to Codecov by the tests workflow)
- **History**:
  - 2023-06-22: introduced in _python-bootstrap, openzim/overview#16

### COM-PRE-COMMIT: pre-commit hooks

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: repo
- **Check**: automated (`.pre-commit-config.yaml` present, tool versions identical to those used by CI)
- **History**:
  - 2023-06-22: introduced in _python-bootstrap, openzim/overview#16

**Why**: contributors get the same feedback locally as from CI, before pushing.

### COM-CI-RUNNER-SUPPORTED: Supported CI runners

- **Level**: MUST
- **Baseline**: yes
- **Scope**: repo
- **Check**: automated (no workflow uses a runner image deprecated or removed by GitHub)
- **History**:
  - 2026-12-14: introduced

### COM-CI-RUNNER-LATEST: Latest CI runners

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: repo
- **Check**: automated (`runs-on` uses the latest Ubuntu LTS from [targets.yaml](targets.yaml), with an explicit version)
- **History**:
  - 2026-12-14: introduced (target Ubuntu 26.04)

Runners are explicitly versioned (`ubuntu-26.04`, not `ubuntu-latest`) so that
upgrades are deliberate.

## Dependencies

Version pinning rules depend on the stack, see [stack-python.md](stack-python.md)
and [stack-node.md](stack-node.md).

### COM-DEPS-SECURITY: No known vulnerable dependency

- **Level**: MUST
- **Baseline**: yes
- **Scope**: component
- **Check**: automated (no open Dependabot alert of high or critical severity older than 30 days)
- **History**:
  - 2026-12-14: introduced

### COM-DEPS-OPENZIM: Latest openZIM libraries

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: automated (each `depends_on` library from [inventory.yaml](../inventory.yaml) is used at its latest major version)
- **History**:
  - 2026-12-14: introduced

**Why**: fixes and features (metadata validation, rewriting, ...) are implemented once
in our libraries; components stuck on an old major version do not benefit from them,
and slow down libraries evolution.

### COM-DEPS-FRESH: Up-to-date dependencies

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: component
- **Check**: automated (for each direct dependency, no newer release *within the same major version* was published more than 6 months ago)
- **History**:
  - 2026-12-14: introduced

Minor and patch releases of dependencies are adopted within 6 months. Dependencies
are upgraded at least before each release (see
[COM-RELEASE-ISSUE](#com-release-issue-release-checklist-issue)).

New major versions are not covered here, see
[COM-DEPS-MAJORS](#com-deps-majors-major-versions-adoption).

### COM-DEPS-MAJORS: Major versions adoption

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: component
- **Check**: automated (no direct dependency has a newer major version released more than 12 months ago)
- **History**:
  - 2026-12-14: introduced

New major versions of dependencies are adopted within 12 months of their release.
When a major version cannot be adopted (breaking change too costly, incompatibility
with another dependency...), an issue in the component repository explains why.

**Why**: adopting a major version is sometimes a project on its own; it is tracked
separately from routine upgrades so that it is planned rather than blocking them.
The overview lists, per component, the dependencies lagging behind a major version.

Our own libraries are covered by the stricter
[COM-DEPS-OPENZIM](#com-deps-openzim-latest-openzim-libraries).
