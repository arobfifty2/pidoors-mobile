# M5.2 | Isolated compatibility review

Review against develop at a877d70cea0890e5ccc0ec52279a699d9375c472 (0.4.11). These files are outside the application, installer and migration paths. No PHP endpoints, runtime migration, controller changes, mobile builds or real issuance. M5.3 requires separate review.

[API, policy and state contract](API.md) · [Transition matrix](rules.json) · [Lab DDL](proposal.sql) · [Legacy fixtures](legacy.sql) · [Synthetic identities](seed.sql) · [Transaction probes](transactions.sql)

[Review decisions, acceptance criteria and Debian 13 recovery](REVIEW.md)

## Proposed relationships

```mermaid
erDiagram
    EMPLOYEES ||--o{ DIRECTORY_LINKS : maps
    EMPLOYEES ||--o{ CARD_LINKS : owns
    CARDS ||--o| CARD_LINKS : identifies
    EMPLOYEES ||--o{ ENROLLMENTS : receives
    ENROLLMENTS ||--o| DEVICES : binds
    DEVICES ||--o{ CREDENTIALS : carries
    CREDENTIALS ||--o| CREDENTIALS : replaces
    CREDENTIALS ||--o| POLICY : assigned
    ACCESS_GROUPS o|--o{ POLICY : scope
    ACCESS_SCHEDULES o|--o{ POLICY : timing
    ACCESS_SCHEDULES ||--o{ SCHEDULE_WINDOWS : contains
    USERS ||--o{ OPERATIONS : "panel actor only"
    OPERATIONS ||--|{ EVENTS : correlates
```

Uppercase names omit the m52_ prefix for proposed tables. USERS is the separate panel store. Its audit edge is logical, never an employee join or cross-database foreign key. Events also support employee and system actors and logical subjects. Existing holidays and door restrictions remain common constraints. Directory links reserve a tenant/object pair for future Entra ID mapping. No network integration. Never match on names, email or coincident IDs.

One employee may have many physical cards and devices. The bridge references cards.id. Deleting a card removes only its bridge. No legacy rights derive from the bridge. Existing administrative tools may edit or remove groups and schedules. Deleted policy dependencies become NULL and must deny. A server policy resolver must also handle renames and legacy edits before deployment. No separate door list for mobile. See the contract for exactly one rule source per presented credential.

## Reproduce from repository root

Use a disposable, unprivileged local workspace with Python 3, PHP CLI and portable MariaDB including mariadb-install-db and mariadbd. No packages, network services, configured DSN or application bootstrap required. Use a reviewed checkout only. Tests execute extracted local helper definitions. Never serve this directory. Do not source SQL files manually.

```powershell
python -B review/m52/test_contract.py
php -n review/m52/legacy.php
python -B review/m52/lab.py C:\lab\mariadb-11.8.5-winx64\bin
```

Only the executable directory is supplied. The runner chooses a new private temporary directory and invokes short-lived bootstrap processes with --no-defaults and --skip-networking. No service installation, client connections, device imports, production configuration or live database. No real invitations, passwords, hardware IDs or signing material. Windows x64 tested. Linux packaging and filesystem behavior need separate verification.

## Migration and recovery drill

1. Confirm the pinned source and engine version. Initialize an empty disposable data directory. Extract the panel users CREATE statement from install.sh. Apply the repository database_migration.sql to private users and access databases. Test the proposal on the empty schema independently.
2. Load only fictional physical data and disabled password placeholders. Assert existing cards, group, schedule windows, holiday and panel privileges. Stop the bootstrap process cleanly before copying the whole fixture directory. No hot copies.
3. Apply proposal.sql, load seed.sql once, rerun DDL with populated records, verify legacy facts and exercise constraints. DDL can commit independently. IF NOT EXISTS only handles matching definitions. Never interpret this as drift repair.
4. Exercise rollback, independent revocation, legacy edits and an audit uniqueness failure. Verify persisted results from a new process. A disconnect rollback is a database property. Future handlers must explicitly roll back every failure.
5. Restore the stopped pre-change snapshot into another empty directory with the identical engine. Recheck baseline facts and absence of proposal tables. Simulate interrupted DDL and rerun. Separately exercise nullable unscanned cards. The API supports id:<n> while the checked-in base schema declares card_id NOT NULL. The nullable variant is a synthetic compatibility case only.
6. On any unexpected error stop. Discard the lab and reproduce from the clean checkout. The runner removes temporary files on normal exit. No production rollback script. Before any later rollout inventory actual types, keys, engines, schema drift, duplicate links and orphan groups. Require a separate backup/restore rehearsal and retention plan. Disable future mobile writes first and preserve audit history. Never restore an old snapshot over newer production changes.

## Results and limits

Windows, Python 3.13, PHP 8.4.28 CLI, MariaDB 11.8.5 portable. Base source blobs compared with GitHub. All checks below passed.

| Suite | Evidence | Boundary |
| --- | --- | --- |
| test_contract.py | 11 tests. Direct doors, JSON/CSV groups, wildcard, absent schedule, legacy TIME, multiple/overnight windows, recurring holiday, admin route markers, roles, duplicate acceptance, lifecycle, revocation and independent sync | Extracted controller helpers, static UI markers and contract oracle only |
| legacy.php | 6 session/admin/CSRF cases and 2 card lookup forms | Real helper bodies with fake session, CSRF verifier, error responder and PDO. No HTTP traffic |
| lab.py | 12 checkpoints including 5 expected constraint errors, empty and populated migration, rerun, transaction isolation, failed audit, cold restore, partial DDL and nullable variant | Real local MariaDB. No simultaneous sessions, network, performance or production data |

The admin and lifecycle tests do not establish enforcement by future routes. Outstanding work includes racing invitation consumption, authenticated HTTP and ownership checks, immutable audit permissions, idempotency storage, employee identity proof, protected key binding, dependency edits, timezone/DST, end-to-end CSV round trips, browser accessibility, actual controller cache parity and recovery on target Linux. No corrective changes to existing PHP or controller logic are implied.

## Mobile handoff and gates

Keep the current simulator as an offline contract fixture. Later split employee reads and acceptance from admin-only simulation methods. Add an employee client behind the employee interface and run identical synthetic state fixtures against a stub before enabling any network transport. Map server revisions and expiry into display state. Refresh on reconnect and reject stale responses. Never use cached display state to authorize. Exclude Simulation Lab, fixtures and admin controls from employee build inputs. Preserve the separate diagnostic BLE adapter in lab builds. No dependency on Raspberry Pi, a particular BLE implementation or cloud identity.

The upstream README describes free use, modification and distribution. Formal licensing terms, attribution, third-party notices and branding still need clarification before derivative integration or distribution. Independent security review and human approval remain required. This draft does not authorize M5.3.
