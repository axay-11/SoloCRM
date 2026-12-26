# SoloCRM

A personal CRM for freelance outreach: who you contacted, what they said, and when to follow up next.

- **Backend** — Python, FastAPI, layered architecture
- **Database** — MongoDB (async PyMongo driver)
- **Frontend** — Preact + Vite (about 12 KB gzipped)

## Running it

Requires Python 3.11+, Node 20+, and MongoDB running on `localhost:27017`.

```bash
make install   # once: creates backend/.venv and backend/.env, installs frontend packages
make start     # builds the UI and serves everything on http://127.0.0.1:8000
```

For development, run `make api` and `make web` in two terminals and open http://localhost:5173
(hot reload; `/api` is proxied to the backend). `make test` runs the backend tests against a
separate `solocrm_test` database.

Interactive API docs: http://127.0.0.1:8000/docs

All settings live in `backend/.env` (created from `backend/.env.example` by `make install`). Every
setting except the reminder emails is required: the server will not start if one is missing. Edit that file to point at a
different MongoDB or database name, then restart.

## Logging in and users

Everything except the login screen needs an account. On first start the server creates one
**super admin**:

| Username | Password |
| --- | --- |
| `admin` | `Admin@12345` |

Log in, then change the password from the menu under your name (top right). To start with different
credentials, change `SOLOCRM_ADMIN_USERNAME` / `SOLOCRM_ADMIN_PASSWORD` in `backend/.env` *before* the
first start; they are only used to create the account, never to overwrite it.

Admins add more people on the **Users** page. There are two roles:

| | Admin | User |
| --- | --- | --- |
| View dashboard, contacts and interactions | ✓ | ✓ |
| Edit a contact, log and edit interactions | ✓ | ✓ |
| Create contacts | ✓ | — |
| Delete contacts and interactions | ✓ | — |
| Create users, change roles, reset passwords, deactivate | ✓ | — |
| View the audit log | ✓ | — |

Users are deactivated rather than deleted, so the record of who did what stays intact. The super
admin cannot be demoted or deactivated, and only they can change their own account.

Each contact records who created it and who last updated it; each interaction records who logged it.

### Audit log

Admins get an **Audit log** page showing who did what and when, newest first, with filters for
user, kind of activity and date. It records:

- logins, logouts, failed login attempts (with the username tried) and password changes;
- users created or changed (role, name, activated / deactivated, password reset);
- contacts created, edited (each changed field with its old and new value) and deleted;
- interactions logged, edited and deleted, including the contact status / follow-up they changed.

Passwords are never written to the log. Entries cannot be edited or deleted from the app.

### Reminders

- **In the app:** the bell in the top bar counts follow-ups that are overdue, due today or due
  tomorrow, and lists them.
- **By email (optional):** the day before a follow-up is due, one email lists everyone to get back
  to. It goes out from 9:00 India time; follow-ups scheduled later that day are emailed within about
  10 minutes. Fill in the `SOLOCRM_SMTP_*` and `SOLOCRM_REMINDER_*` settings (see
  `backend/.env.example`) and restart to turn it on. Failed emails are retried.

### Theme

The ☾ / ☀ button in the top bar switches between light and dark. The choice is remembered in the
browser; until you pick one, the app follows your system setting.

The server binds to `127.0.0.1`. If you expose it to other machines, put it behind HTTPS and set
`SOLOCRM_COOKIE_SECURE=true`.

## Deploying with Docker

`Dockerfile` and `docker-compose.yml` run the app and its own MongoDB as one isolated project:

```bash
cp deploy.env.example .env    # then set MONGO_PASSWORD and SOLOCRM_ADMIN_PASSWORD
docker compose up -d --build
```

The app listens on `127.0.0.1:8010` only. Put a reverse proxy with HTTPS in front of it and then set
`SOLOCRM_COOKIE_SECURE=true`. Data lives in the `solocrm_mongo_data` Docker volume; back it up with
`docker compose exec db mongodump` (see `docker compose exec db mongodump --help`).

### Automatic deploys

Every push to `main` runs `.github/workflows/deploy.yml`: the backend tests and a frontend build
first, and only if they pass, a deploy to the server (https://crm.duostack.tech).

The deploy connects with an SSH key (repository secret `DEPLOY_SSH_KEY`) that can only run
`deploy/solocrm-deploy.sh` on the server. That script pulls the pushed commit into `/opt/solocrm`
and rebuilds the app container. It never restarts the database container, never removes its
volume, and never writes to the server's `.env` (which is not in git). If the build fails, the
running app is left as it is.

A new setting therefore has to be added to `/opt/solocrm/.env` on the server by hand *before* the
code that needs it is pushed.

## How it works

- **Contact** — a point of contact at a client: name, company, role, email/phone/profile, source,
  pipeline status, notes, and the next follow-up date.
- **Interaction** — one outreach or conversation: date, channel, what you sent, and their response
  (no reply yet / positive / neutral / negative, plus what they said).

Logging an interaction also sets the contact's next follow-up date and moves its status forward
(New → Contacted → Replied; later stages only change when you pick them). If a reply arrives later,
use **Record reply** on that interaction.

The **Follow-ups** page lists what is overdue, due today, and due in the next 7 days.

## Backend layout

```
backend/app/
├── main.py            App factory, Mongo connection lifecycle, error handling
├── core/              Settings, domain exceptions, password hashing and session tokens
├── models/            Domain enums (statuses, channels, response types)
├── schemas/           Pydantic request/response models
├── api/               HTTP layer: routes (v1/), dependency wiring and auth checks (deps.py)
├── services/          Business rules: status auto-advance, follow-up buckets, cascade delete,
│                      login sessions, user management
└── repositories/      MongoDB access; the only layer that knows about collections and BSON
```

Requests flow `api → services → repositories → MongoDB`; each layer only calls the one below it.

### API

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/v1/auth/login`, `/auth/logout` | Start / end a session |
| GET | `/api/v1/auth/me` | The logged-in user |
| POST | `/api/v1/auth/password` | Change your own password |
| GET, POST | `/api/v1/users` | List / create users (admin) |
| PATCH | `/api/v1/users/{id}` | Rename, change role, reset password, deactivate (admin) |
| GET | `/api/v1/audit-logs` | Audit log, filterable by user / category / contact / date (admin) |
| GET | `/api/v1/dashboard` | Counts plus overdue / today / upcoming follow-ups |
| GET, POST | `/api/v1/contacts` | List (search, filter, sort, paginate) / create (admin) |
| GET, PATCH, DELETE | `/api/v1/contacts/{id}` | Read / update / delete (admin; also deletes its interactions) |
| GET, POST | `/api/v1/contacts/{id}/interactions` | Timeline / log an interaction |
| PATCH, DELETE | `/api/v1/interactions/{id}` | Edit (e.g. record a reply) / delete (admin) |

### Data notes

- Five collections: `contacts` and `interactions` (linked by `contact_id`), `users`, `sessions`,
  and `audit_logs`.
- Passwords are stored as salted scrypt hashes. A login is a random token kept in an HttpOnly,
  SameSite=Strict cookie; the database stores only its hash, and expired sessions are removed
  automatically (TTL index).
- `created_by` / `updated_by` hold a small copy of the user (`id`, `username`, `name`).
- Each contact carries a summary of its latest interaction (`last_contacted_on`, `last_response`,
  `interaction_count`), so lists and the dashboard are single-collection queries.
- Follow-up and contact dates are stored as `YYYY-MM-DD` strings, which avoids timezone drift.

## Backup

```bash
mongodump --db solocrm --out ~/solocrm-backup
```
