# Scrapers requirements (`SCR-`)

Apply to every component with the `scraper` profile.

## Zimfarm integration

### SCR-OFFLINER-DEF: Offliner definition

- **Level**: MUST
- **Baseline**: yes
- **Scope**: component
- **Check**: automated (`offliner-definition.json` at repository root, valid, published by the `update-zim-offliner-definition` workflow on push to `main` and on release)
- **History**:
  - 2025-10-16: introduced, openzim/overview#63

The scraper describes its CLI flags in `offliner-definition.json`, kept in sync with
the CLI in the same PR. It is pushed to Zimfarm with the
[reusable workflow](../.github/workflows/update-zimfarm-offliner-definition.yaml) of
this repository.

Does not apply to scrapers which are not run directly by Zimfarm (declared as an
exemption in [inventory.yaml](../inventory.yaml)).

**Why**: Zimfarm learns how to run each scraper version from this file; a stale
definition means recipes cannot use new flags, or fail on removed ones.

### SCR-ZIM-METADATA-MAPPING: ZIM metadata mapping

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: component
- **Check**: automated (`zimMetadata` in `offliner-definition.json` maps at least Name, Title, Description, LongDescription, Creator, Publisher, Language and Illustration)
- **History**:
  - 2026-06-15: introduced

A scraper with no flag to customize one of these metadata has to add one: every
recipe must be able to set every metadata.

**Why**: lets Zimfarm and the CMS know which flag sets which ZIM metadata, without
scraper-specific code.

### SCR-OUTPUT: Standard output folder

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: automated (`stdOutput: true` in `offliner-definition.json`)
- **History**:
  - 2026-12-14: introduced

The scraper writes its ZIM(s) to the folder passed with `--output`.

### SCR-PROGRESS: Progress file

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: automated (`stdStats: true` in `offliner-definition.json`) + manual (file content during a run)
- **History**:
  - 2026-12-14: introduced

The scraper accepts `--stats-filename <path>` and regularly (at least every minute when
progress changes) writes to it a JSON object:

```json
{"done": 123, "total": 456, "partialZim": false}
```

- `done` and `total` are integers, `done <= total`; `total` may grow during the run;
- `partialZim` is optional, `true` when the ZIM will be produced but some content is
  knowingly missing (e.g. a limit was reached).

**Why**: Zimfarm shows progress to editors and operators, and estimates
remaining time. Without it, a long task cannot be distinguished from a stuck one.

## Command line

### SCR-CLI-METADATA: Standard metadata flags

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: component
- **Check**: automated (flag names in `offliner-definition.json`)
- **History**:
  - 2026-12-14: introduced

ZIM metadata and filename are customizable with these flags, when the scraper
produces a single ZIM:

| Flag | Metadata |
|---|---|
| `--name` | Name |
| `--title` | Title |
| `--description` | Description |
| `--long-description` | LongDescription |
| `--creator` | Creator |
| `--publisher` | Publisher (default: `openZIM`) |
| `--tags` | Tags |
| `--zim-file` | ZIM filename |

**Why**: recipe editors should not need to learn a new vocabulary for each scraper.

**How to comply**: renaming a flag breaks existing recipes; it has to be coordinated with
a recipe migration in Zimfarm.

### SCR-CLI-COMMON: Standard technical flags

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: component
- **Check**: automated (`--help` output)
- **History**:
  - 2026-12-14: introduced

`--version`, `--debug` (verbose logs), and `--tmp-dir` (where temporary files are written).

## ZIM content

### SCR-ZIM-METADATA: Valid ZIM metadata

- **Level**: MUST
- **Baseline**: yes
- **Scope**: component
- **Check**: automated (`zimcheck` on the integration tests ZIM)
- **History**:
  - 2026-12-14: introduced

All mandatory ZIM metadata are set and valid, including a 48x48 PNG `Illustration`.
Using python-scraperlib (or node-libzim helpers) metadata validation is the
recommended way to comply.

### SCR-ZIM-OFFLINE: Fully offline

- **Level**: MUST
- **Baseline**: yes
- **Scope**: component
- **Check**: manual (browse the ZIM with network disabled and the browser console open)
- **History**:
  - 2026-12-14: introduced

The ZIM never requests online resources (scripts, styles, fonts, images, API calls...).
Links to online pages are allowed, as links.

**Why**: ZIMs are used offline; online requests both fail and leak user activity.

### SCR-ZIM-JS: JavaScript policy

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: manual
- **History**:
  - 2025-11-28: introduced, openzim/overview#62

JavaScript usage follows [Architect your ZIM file](https://wiki.openzim.org/wiki/Architect_your_ZIM_file).
When the scraper controls the HTML, content stays readable without JavaScript.

### SCR-ZIM-DARK: Dark mode

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: manual (with the [dark-theme reference ZIM](../reference-zims/dark-theme/) as a comparison point)
- **History**:
  - 2025-10-24: introduced, openzim/overview#53

ZIM content follows the reader preference through the `prefers-color-scheme` CSS media
feature and declares `color-scheme`. The dark theme comes from upstream when it has one,
and is designed by us otherwise.

### SCR-ZIM-RESPONSIVE: Responsive layout

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: manual (browse the ZIM at 360px and 1920px width)
- **History**:
  - 2026-12-14: introduced

ZIM content is usable from phone (360px wide) to desktop screens, without horizontal scrolling.

### SCR-ZIM-UI-LANGUAGE: UI in content language

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: component
- **Check**: manual
- **History**:
  - 2026-12-14: introduced

UI strings added by the scraper (navigation, buttons, about page...) are in the ZIM
language when a translation is available, English otherwise.

## Tests

### SCR-INTEGRATION-TESTS: Integration tests

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: automated (tests workflow runs the scraper and `zimcheck` on its output)
- **History**:
  - 2026-08-27: introduced

The tests workflow runs the scraper on at least one small, representative
configuration (ideally less than 5 minutes) and checks the resulting ZIM with `zimcheck`.
`maps` is the reference implementation.

### SCR-DAILY-TESTS: Daily tests

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: component
- **Check**: automated (scheduled workflow running integration tests at least daily)
- **History**:
  - 2026-08-27: introduced

**Why**: upstream websites and APIs change without notice; we should know before
Zimfarm tasks start failing.

## Not standardized yet

These topics are still under discussion, and will become requirements once settled:

- Kiwix private tags (`_ftindex`, `_pictures`, ...): openzim/overview#82
- Illustrations with transparent background: openzim/overview#97
- ZIM paths / URLs conversion: openzim/overview#92
