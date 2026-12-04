# Task Management API

## Live Demo

**Currently unavailable.** A hosted demo previously ran at <https://task-management-api-b7vo.onrender.com/>. As of 22 November 2026 that Render service is suspended, so the hosted API and `/docs` page are not available.

Use the one-command local demo below and open the interactive docs at <http://127.0.0.1:8000/docs>.

A portfolio REST API for managing tasks, built with **FastAPI**, **SQLAlchemy**, and **SQLite**. There is **no authentication**; do not treat this as a production service.

This project demonstrates core backend skills expected of a junior Python developer:
- RESTful API design
- Request/response validation with Pydantic
- Database models and sessions with SQLAlchemy
- Filtering & pagination
- Proper HTTP status codes and error handling
- Automated tests with pytest

**Requires Python 3.12 or later.** Continuous integration runs on Python 3.12.

---

## Features

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | API info |
| `/health` | GET | Health check (pings the database with `SELECT 1`) |
| `/tasks` | POST | Create a task |
| `/tasks` | GET | List tasks (filters + pagination; `{items, total, limit, offset}` envelope) |
| `/tasks/{id}` | GET | Get a single task |
| `/tasks/{id}` | PATCH | Partially update a task |
| `/tasks/{id}` | DELETE | Delete a task |

**Task fields:** `title`, `description`, `priority` (`low` / `medium` / `high`), `completed`, timestamps.

Titles are stripped of surrounding whitespace and cannot be blank. `created_at` and `updated_at` are UTC and serialized as ISO 8601 with a `Z` suffix. List results are ordered by `created_at` descending, then `id` descending so pagination stays stable when timestamps match.

`GET /tasks` returns a total-count envelope, not a bare JSON array:

```json
{
  "items": [ /* Task objects for this page */ ],
  "total": 5,
  "limit": 50,
  "offset": 0
}
```

`offset` is the `skip` query parameter. `total` is the number of rows matching the current filters, not the size of the current page. This is a breaking change from earlier versions that returned a raw array.

---

## Quick Start

```bash
# 1. Clone / enter the project
cd task-management-api

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 3. Install dependencies (editable install + test/lint tools)
pip install -e ".[dev]"
# alternatively: pip install -r requirements.txt

# 4. Run the server
uvicorn app.main:app --reload
```

Open interactive docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### One-command local demo

From the project root, with the virtual environment activated and dependencies installed:

```bash
python scripts/seed.py && uvicorn app.main:app
```

This loads five synthetic (fictional) tasks and starts the API at <http://127.0.0.1:8000>. If `tasks.db` already has rows, the seed script leaves them unchanged; pass `--reset` to replace them with the demo set. Then try `/docs` or the curl examples below.

---

## Example Usage

**Create a task**
```bash
curl -X POST http://127.0.0.1:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "Ship the resume", "priority": "high"}'
```

**List open high-priority tasks** (response is `{items, total, limit, offset}`)
```bash
curl "http://127.0.0.1:8000/tasks?completed=false&priority=high"
```

**Mark a task complete**
```bash
curl -X PATCH http://127.0.0.1:8000/tasks/1 \
  -H "Content-Type: application/json" \
  -d '{"completed": true}'
```

---

## Running Tests and Linters

```bash
pytest -v
ruff check .
ruff format --check .
mypy
```

`ruff` and `mypy` settings live in `pyproject.toml`. mypy is configured strictly for `app/` and `scripts/`. The pytest suite uses a temporary SQLite database. It does not read or write `./tasks.db`.

---

## Project Structure

```
task-management-api/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI routes
│   ├── models.py        # SQLAlchemy models
│   ├── schemas.py       # Pydantic schemas
│   └── database.py      # DB engine & session
├── scripts/
│   └── seed.py          # Synthetic local-demo data
├── tests/
│   ├── conftest.py      # Temp-DB fixtures
│   └── test_api.py      # pytest suite
├── .github/
│   └── workflows/
│       └── tests.yml    # CI
├── .gitignore
├── LICENSE
├── pyproject.toml      # package metadata, ruff, mypy, pytest
├── requirements.txt    # pinned deps (same as pyproject)
└── README.md
```

---

## What I Learned / Focus Areas

- Designing clear REST endpoints and status codes
- Using Pydantic for robust input validation
- SQLAlchemy 2.0 style models and dependency injection
- Writing meaningful automated tests
- Keeping the codebase small, readable, and easy to extend

---

## Future Improvements

- Add user authentication (JWT)
- Switch to PostgreSQL
- Add Docker support
- Rate limiting and better logging

---

Built as a portfolio project for junior Python / backend developer roles.

## License

MIT. See [LICENSE](LICENSE).
