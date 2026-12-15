# Libraries requirements (`LIB-`)

Apply to every component with the `library` profile.

Python and Node.js version support for libraries is specified in
[PY-LATEST](stack-python.md#py-latest-supported-python-versions) and
[NODE-LATEST](stack-node.md#node-latest-supported-nodejs-versions), dependency
constraints in [PY-DEPS-PINNING](stack-python.md#py-deps-pinning-dependencies-constraints).

### LIB-SEMVER: Breaking changes policy

- **Level**: MUST
- **Baseline**: no
- **Scope**: repo
- **Check**: manual (CHANGELOG review)
- **History**:
  - 2026-12-14: introduced

Breaking changes only happen in major versions, and are listed in a dedicated
CHANGELOG subsection with migration instructions.

### LIB-DEPRECATION: Deprecation before removal

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: repo
- **Check**: manual
- **History**:
  - 2026-12-14: introduced

Public APIs are deprecated (runtime warning + CHANGELOG entry) in at least one minor
release before being removed.

**Why**: downstream projects upgrade at their own pace, and a `best-effort` scraper
may only be upgraded once a year.

### LIB-TYPED: Typed public API

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: automated (`py.typed` marker or `.pyi` stubs for Python, type declarations for Node.js)
- **History**:
  - 2026-12-14: introduced

### LIB-DOCS: API documentation

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: repo
- **Check**: automated (documentation built in CI and published)
- **History**:
  - 2026-12-14: introduced

### LIB-BINARIES: Prebuilt binaries

- **Level**: MUST
- **Baseline**: yes
- **Scope**: component
- **Check**: automated (published wheels / prebuilt binaries)
- **History**:
  - 2026-12-14: introduced

Applies only to libraries with compiled code (python-libzim, node-libzim).

Each release ships prebuilt binaries for every supported runtime version on Linux
(x86_64, aarch64), macOS (x86_64, arm64) and Windows (x86_64), so users never need
a compiler.

### LIB-DOWNSTREAM: Downstream visibility

- **Level**: MAY
- **Baseline**: no
- **Scope**: repo
- **Check**: manual
- **History**:
  - 2026-12-14: introduced

Before a major release, downstream components (see `depends_on` in
[inventory.yaml](../inventory.yaml)) are checked for impacts, and their maintainers
informed.
