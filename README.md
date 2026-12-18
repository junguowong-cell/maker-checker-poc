# Maker-Checker Application Management — POC

A small, local-first workflow demo with a React frontend, a FastAPI REST API and persistent MySQL storage. Uses SQLAlchemy Core with parameterized SQL. No Docker, ORM models, migration framework or authentication service.

## Target versions

| Component | Version |
|---|---|
| Python | 3.14.11 |
| React / React DOM | 19.3.1 |
| Vite | 8.4.4 |
| FastAPI | 0.168.3 |
| SQLAlchemy | 2.1.10 |
| MySQL | 8.4 LTS |
| IDE | VS Code |

The React, React DOM, Vite, FastAPI and SQLAlchemy versions are pinned. Uvicorn and the MySQL Connector/Python DBAPI driver are also pinned. FastAPI installs Pydantic transitively, but this POC continues to use native dictionaries and manual validation. SQLAlchemy Core replaces direct connector calls; the application still uses the original plain SQL schema and seed files.

## Architecture

```text
Browser
  React + React Router + Context + CSS
      | native fetch, X-User-Role header
      v
Vite proxy (/api) -> FastAPI controllers (app.py)
      -> Service (service.py)
      -> Repository (repository.py)
      -> Database connection (db.py)
      -> MySQL / InnoDB
```

```text
maker-checker-fastapi-poc/
  frontend/
    src/                  React pages, shared components, API client and CSS
    index.html
    package.json
    package-lock.json
    vite.config.js
  backend/
    app.py                HTTP controllers and JSON error handling
    service.py            Role, field and workflow validation
    repository.py         Parameterized SQL, transactions and row locking
    db.py                 MySQL connection configuration
    requirements.txt     Runtime dependencies
    requirements-dev.txt Test dependencies
    tests/                unittest tests and optional MySQL integration tests
  database/
    schema.sql
    seed.sql
  README.md
```

## Prerequisites (Windows)

- Python 3.14.11; include Python in PATH.
- Node.js 22.12+ or 24 LTS, including npm. (Vite 8 requires Node 20.19+ or 22.12+.)
- Visual Studio Code with the Microsoft Python extension recommended.
- MySQL Server 8.4 LTS (local native installation), running on port 3306, and the MySQL command-line client or MySQL Workbench.
- PowerShell (or adapt commands to Command Prompt).

Extract the ZIP, then open the extracted `maker-checker-fastapi-poc` folder in Windows Terminal or your IDE.

### Open in VS Code

Open this extracted project root with **File > Open Folder**. Use two integrated PowerShell terminals for the following database/backend and frontend steps. After creating the virtual environment, use **Python: Select Interpreter** and select `backend/.venv/Scripts/python.exe`. The included workspace settings point to that interpreter. No VS Code extension is required simply to run the terminal commands.

### 1. Initialize MySQL

In PowerShell, from the project root:

```powershell
mysql -u root -p
```

If the command is not found, add your installed MySQL Server's `bin` directory to PATH, or use the MySQL Command Line Client. At the MySQL prompt (replace the sample installation paths/password):

```sql
SOURCE C:/path/to/maker-checker-fastapi-poc/database/schema.sql;
SOURCE C:/path/to/maker-checker-fastapi-poc/database/seed.sql;

CREATE USER IF NOT EXISTS 'maker_checker'@'localhost' IDENTIFIED BY 'replace-with-local-password';
GRANT SELECT, INSERT, UPDATE ON maker_checker.* TO 'maker_checker'@'localhost';
EXIT;
```

Use forward slashes and an actual absolute path for SOURCE. Alternatively, open and execute both SQL scripts in MySQL Workbench using an admin connection, then run the CREATE USER and GRANT statements in a query tab.

If you already created this MySQL user, use its existing password. If MySQL reports an access-denied error, double-check the account's host and password. The normal application only needs SELECT, INSERT and UPDATE. Use a unique local password; do not commit credentials.

The scripts create the database/table if absent and seed three records without overwriting existing application details.

### 2. Run FastAPI (terminal 1)

Open PowerShell at the project root:

```powershell
cd backend
py -3.14 --version
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

$env:DB_HOST = "127.0.0.1"
$env:DB_PORT = "3306"
$env:DB_NAME = "maker_checker"
$env:DB_USER = "maker_checker"
$env:DB_PASSWORD = "replace-with-local-password"

.\.venv\Scripts\python.exe app.py
```

Confirm the version reports Python 3.14.11. No virtual environment activation is required. FastAPI runs on Uvicorn at http://127.0.0.1:5000. API documentation is available at http://127.0.0.1:5000/docs (the README shows the JSON request examples).

The environment variables apply to this terminal session. Set them again when opening a fresh terminal. DB_HOST, DB_PORT, DB_USER and DB_NAME have the defaults above; DB_PASSWORD defaults to empty.

### 3. Run React (terminal 2)

Open another PowerShell window at the project root:

```powershell
cd frontend
npm ci
npm run dev
```

Visit http://127.0.0.1:5173.

Vite proxies relative `/api` requests to FastAPI, so no CORS middleware or external HTTP client is required. Keep both terminals running while using the app; stop either with Ctrl+C.

To build the frontend:

```powershell
npm run build
npm run preview
```

The preview is available at http://127.0.0.1:4173 and also proxies API calls to FastAPI. Neither this local Uvicorn configuration nor Vite preview is a production deployment.

## Workflow

| Current state | Role | Action | Next state |
|---|---|---|---|
| New | MAKER | Save draft | DRAFT |
| New | MAKER | Submit | PENDING_CHECKER |
| DRAFT | MAKER | Edit / save draft | DRAFT |
| DRAFT | MAKER | Submit | PENDING_CHECKER |
| PENDING_CHECKER | CHECKER | Approve | CLOSED |
| PENDING_CHECKER | CHECKER | Reject | PENDING_CHECKER (no write) |

All other transitions are disallowed. All three provisional fields are mandatory for submission; draft values can be blank. Application names and applicant names are limited to 150 characters; description is limited to 4,000 characters. IDs are numeric primary keys, while application numbers are unique, generated server-side. Audit dates are stored as UTC and displayed in the browser's local time zone.

The list is available to both roles and displays summary fields for all records. Makers may edit drafts and view submitted/closed applications; checkers may open pending/closed applications, but not drafts. Reject only checks role/state and returns a message. Switching the role returns to the landing page, discarding unsaved form changes. The role is retained in sessionStorage for the current tab.

## API

All endpoints take the `X-User-Role` header (MAKER or CHECKER). JSON write requests take `Content-Type: application/json`.

| Method | Endpoint | Role | Success |
|---|---|---|---|
| GET | /api/v1/applications | Both | 200, summaries |
| GET | /api/v1/applications/{id} | Both (checker cannot open drafts) | 200, details |
| POST | /api/v1/applications | MAKER | 201, created application |
| PUT | /api/v1/applications/{id} | MAKER | 200, updated draft |
| POST | /api/v1/applications/{id}/submit | MAKER | 200, submitted application |
| POST | /api/v1/applications/{id}/approve | CHECKER | 200, closed application |
| POST | /api/v1/applications/{id}/reject | CHECKER | 200, no change |

Example JSON for a newly created application:

```json
{
  "application_name": "System access",
  "applicant_name": "Alex Tan",
  "description": "Request access to finance reports.",
  "status": "DRAFT"
}
```

POST creation defaults to DRAFT. Specify PENDING_CHECKER to submit directly. PUT updates all three form fields and preserves DRAFT. Submit on a saved draft accepts either no body (validate stored fields), or a complete form body (save and submit atomically). State is controlled by the endpoint, not arbitrary client values. Approve and reject need no body.

Example from PowerShell:

```powershell
$headers = @{"X-User-Role" = "MAKER"}
Invoke-RestMethod -Uri http://127.0.0.1:5000/api/v1/applications -Headers $headers
```

Errors use `{"error":"message"}`: 400 validation, 403 forbidden role, 404 missing record, 409 state conflict, 415 wrong content type, 503 database error. SQL parameters are bound separately from statements, and transitions lock the selected row in a transaction before validating and updating. A second approval therefore receives 409 after the first completes.

## Acceptance checklist

1. Select Maker in the header.
2. Click New application and enter data (or leave it incomplete).
3. Save draft and verify the DRAFT row appears.
4. Click Edit draft. Change the details; confirm that the same ID is updated.
5. Submit with all three fields completed. Verify Pending Checker.
6. Select Checker.
7. Click Check application; verify read-only details.
8. Optionally click Reject; verify status and audit fields do not change.
9. Click Approve; verify that the row becomes Closed.
10. Refresh the browser. Verify the same ID and closed status remain.
11. Stop and restart FastAPI if desired; the application remains in MySQL.

Cancel on the form returns without saving.

## Tests

In the backend terminal, first install the optional test dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The default suite tests controller/service rules with an in-memory mocked repository, SQL guards and SQLAlchemy transaction-context handling. The two live MySQL integration tests are skipped by default.

To exercise real MySQL end-to-end, configure a disposable database with the same table. The integration tests insert and delete their own rows; grant DELETE to the test account on the disposable database only. For example, as administrator:

```sql
CREATE DATABASE IF NOT EXISTS maker_checker_test;
CREATE TABLE IF NOT EXISTS maker_checker_test.applications LIKE maker_checker.applications;
GRANT SELECT, INSERT, UPDATE, DELETE ON maker_checker_test.* TO 'maker_checker'@'localhost';
```

Then, in the configured backend PowerShell terminal:

```powershell
$env:DB_NAME = "maker_checker_test"
$env:RUN_MYSQL_TESTS = "1"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
Remove-Item Env:RUN_MYSQL_TESTS
$env:DB_NAME = "maker_checker"
```

The integration tests cover persistence across clients, reject without changes, audit timestamps, and concurrent approvals. Do not run the integration tests against a production database.

## Troubleshooting

- **Backend returns 503:** ensure MySQL is running, the SQL scripts were applied and the DB environment variables are correct. Check the backend console for the MySQL error code.
- **Backend unreachable:** start FastAPI, check port 5000 and ensure Vite is running on 5173.
- **npm ci fails:** install a supported Node LTS and confirm internet/registry access. Use the supplied lockfile.
- **403:** check the role selected in the header.
- **409:** the application state has changed; return to the list and reopen the record.

## POC limitations

The simulated role header is deliberately not authentication: anyone able to call the API can set MAKER or CHECKER. Created/updated/approved by contain role names rather than real user identities. There is no per-user ownership, pagination, rejection workflow, maker/checker separation by identity, or production hardening. The draft editor uses last-save-wins for simultaneous draft edits; row locking prevents conflicting state transitions, not stale draft field overwrites.

## Verification of this revision

The frontend production build completed with React/React DOM 19.3.1, Vite 8.4.4 and Node.js 24.24.0. All 13 default backend tests passed under Python 3.14.11, FastAPI 0.168.3 and SQLAlchemy 2.1.10. The optional two integration tests require a live MySQL 8.4 server and were not executed in the build environment. Windows and browser end-to-end execution are not yet independently verified.
