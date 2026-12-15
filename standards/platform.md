# Platform requirements (`PLT-`)

Apply to every component with the `platform` profile.

## Web UIs

Apply only to platform components with the `frontend` stack.

### PLT-UI-DARK: Dark mode

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: manual
- **History**:
  - 2026-12-14: introduced

UI follows the user preference through the `prefers-color-scheme` CSS media feature.

### PLT-UI-RESPONSIVE: Responsive layout

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: manual (at 360px and 1920px width)
- **History**:
  - 2026-12-14: introduced

UI is usable from phone (360px wide) to desktop screens. Complex admin screens may
be read-only on phones.

## Services

### PLT-CONFIG: Configuration from environment

- **Level**: MUST
- **Baseline**: yes
- **Scope**: component
- **Check**: manual
- **History**:
  - 2026-12-14: introduced

Configuration and secrets come from environment variables. No secret is committed
to the repository nor baked into an image.

### PLT-DB-MIGRATIONS: Database migrations

- **Level**: MUST
- **Baseline**: no
- **Scope**: component
- **Check**: automated (Alembic migrations present, CI checks that models and migrations are in sync)
- **History**:
  - 2026-12-14: introduced

Applies only to components owning a database. Every schema change goes through an
[Alembic](https://alembic.sqlalchemy.org/) migration.

### PLT-API-DOC: API documentation

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: component
- **Check**: automated (OpenAPI document served)
- **History**:
  - 2026-12-14: introduced

Applies only to components exposing an HTTP API.

### PLT-HEALTHCHECK: Health monitoring

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: component
- **Check**: manual
- **History**:
  - 2026-12-14: introduced, openzim/overview#72

Applies only to long-running services. The service status is reported by the
repository `healthcheck` component.

### PLT-DEV-ENV: Development environment

- **Level**: SHOULD
- **Baseline**: no
- **Scope**: repo
- **Check**: automated (`dev/docker-compose.yml` present and documented in `CONTRIBUTING.md` or `dev/README.md`)
- **History**:
  - 2026-12-14: introduced

The whole platform can be started locally with Docker Compose.
