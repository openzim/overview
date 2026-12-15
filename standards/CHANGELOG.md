# Standards changelog

All changes to requirements, targets and grading rules are documented here.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## 2026-12-15

### Changed

- Practices already expected before these standards are backdated, so that they are
  not considered new (hence not in grace period):
  - introduced by `_python-bootstrap` (openzim/overview#16): COM-CHANGELOG,
    COM-RELEASE, COM-CI-QA, COM-CI-TESTS, COM-COVERAGE, COM-PRE-COMMIT, PY-PACKAGING,
    PY-TOOLING, PY-DEPS-PINNING, PY-PYPI-TRUSTED, with their later stricter versions
    (hatch-openzim plugin, `qa` hatch environment);
  - single Python version policy (openzim/overview#13): PY-SUPPORTED, PY-LATEST, whose
    Python 3.15 target is dated from Python 3.15 release, as stated in the lifecycle;
  - long-standing practices without recorded decision (COM-LICENSE, COM-README) are
    dated as `_python-bootstrap`.
- COM-CHANGELOG, COM-RELEASE and COM-RELEASE-ISSUE only apply to released software
  (new `released` field in inventory.yaml).
- SCR-ZIM-METADATA-MAPPING: clarify that missing metadata flags have to be added.
- COM-DEPS-FRESH now only covers releases within the same major version; new major
  versions are covered by the new COM-DEPS-MAJORS.

## 2026-12-14

### Added

- Initial version of standards: model (profiles, stacks, tiers, grading, lifecycle,
  tracking), and requirements for all profiles and stacks.
- Requirements formalizing already agreed practices keep their original date:
  SCR-OFFLINER-DEF (openzim/overview#63), SCR-ZIM-DARK (openzim/overview#53),
  SCR-ZIM-JS (openzim/overview#62), NODE-NPM-TRUSTED (openzim/overview#69),
  DOCK-PUBLISH (openzim/overview#104), SCR-INTEGRATION-TESTS, SCR-DAILY-TESTS,
  SCR-ZIM-METADATA-MAPPING.
