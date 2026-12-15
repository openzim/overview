# Frontend stack requirements (`FE-`)

Apply to every component with the `frontend` stack: web UIs embedded in ZIMs (e.g.
`zimui/`) and web UIs we serve (e.g. Zimfarm UI).

These requirements are about *how* the UI is built. What users must get (dark mode,
responsiveness...) is a requirement of the [scrapers](scrapers.md) and
[platform](platform.md) profiles, because it applies whether there is a frontend stack or not.

### FE-SUPPORTED: No end-of-life Node.js for builds

- **Level**: MUST
- **Baseline**: yes
- **Scope**: component
- **Check**: automated (Docker build stage and CI do not use an end-of-life Node.js from [targets.yaml](targets.yaml))
- **History**:
  - 2026-12-14: introduced

### FE-FRAMEWORK: Standard framework

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: component
- **Check**: automated (`package.json`)
- **History**:
  - 2026-12-14: introduced

[Vue.js](https://vuejs.org/) 3, [Vite](https://vite.dev/) and [Vuetify](https://vuetifyjs.com/),
with TypeScript, at their latest major version, built with the latest active LTS Node.js.

**Why**: one stack means knowledge, components and fixes are shared between projects.

### FE-TOOLING: Standard tooling

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: automated
- **History**:
  - 2026-12-14: introduced

Same as [NODE-TOOLING](stack-node.md#node-tooling-standard-tooling): ESLint, Prettier,
committed lock file and `packageManager` declared.

### FE-I18N: Translatable UI

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: component
- **Check**: automated (`vue-i18n` used, no hard-coded user-visible string)
- **History**:
  - 2026-12-14: introduced, openzim/overview#68

UI strings go through [vue-i18n](https://vue-i18n.intlify.dev/); translations are
managed through [TranslateWiki](https://translatewiki.net/).

### FE-A11Y: Accessibility

- **Level**: MAY
- **Baseline**: no
- **Scope**: component
- **Check**: manual
- **History**:
  - 2026-12-14: introduced

UI can be used with the keyboard only, and contrasts meet WCAG 2.2 level AA.
