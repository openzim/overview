# Node.js stack requirements (`NODE-`)

Apply to every component with the `node` stack (Node.js applications and libraries).
Web UIs built with Node.js tooling are covered by [stack-frontend.md](stack-frontend.md).

### NODE-SUPPORTED: No end-of-life Node.js

- **Level**: MUST
- **Baseline**: yes
- **Scope**: component
- **Check**: automated (`engines`, Docker base image and CI do not use an end-of-life Node.js from [targets.yaml](targets.yaml))
- **History**:
  - 2026-12-14: introduced

### NODE-LATEST: Supported Node.js versions

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: automated (`engines` in `package.json`, Node.js version in Dockerfile and CI)
- **History**:
  - 2026-12-14: introduced (target Node.js 26)

Applications (`scraper`, `platform`): run on the latest active LTS Node.js.

Libraries (`library`): support all Node.js LTS versions which are not end-of-life,
including the latest one. CI tests all of them.

### NODE-TOOLING: Standard tooling

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: automated
- **History**:
  - 2026-12-14: introduced

- TypeScript;
- [ESLint](https://eslint.org/) (flat config) and [Prettier](https://prettier.io/);
- a test runner with coverage;
- a committed lock file, and the package manager version declared in `packageManager`.

### NODE-NPM-TRUSTED: npm trusted publishing

- **Level**: MUST
- **Baseline**: no
- **Scope**: repo
- **Check**: automated (publish workflow uses `id-token: write` and no npm token)
- **History**:
  - 2025-12-15: introduced, openzim/overview#69

Applies only when the package is published on npm. Publication uses
[trusted publishing](https://docs.npmjs.com/trusted-publishers), not tokens.
