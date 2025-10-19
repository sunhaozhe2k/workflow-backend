# workflow-backend

Demo backend project that showcases a workflow orchestration API built with FastAPI, SQLAlchemy, Alembic, Pydantic, and Socket.IO.

## Project structure

```
workflow-backend/
├── alembic/
│   ├── env.py
│   └── script.py.mako
├── alembic.ini
├── app/
│   ├── __init__.py
│   ├── database.py
│   ├── main.py
│   ├── models.py
│   ├── routers/
│   │   └── workflow.py
│   └── schemas.py
├── requirements.txt
└── README.md
```

> Note: `app/__init__.py` is intentionally empty so that the `app` directory is treated as a package.

## API overview

| Method & Path             | Description                                 |
|---------------------------|---------------------------------------------|
| `POST /workflow/save`     | Save a workflow definition to the database. |
| `GET /workflow/{id}`      | Fetch a workflow definition and its tasks.  |
| `POST /workflow/start`    | Start executing a workflow asynchronously.  |
| `POST /executor/status`   | Receive executor progress updates.          |
| `POST /executor/result`   | Receive final task results.                 |

During `/workflow/start` execution the service emits real-time Socket.IO events:

- `workflow_started` – initial event with workflow and task IDs.
- `task_update` – fired when a task status changes or results are stored.
- `workflow_complete` – fired after all tasks are simulated.

## Socket.IO namespace

The server exposes Socket.IO on the default namespace `/`. Connect a client and listen for the events listed above to display progress updates in real time.

## Database setup

1. Ensure PostgreSQL is running and create a database (example uses `workflow`).

   ```bash
   createdb workflow
   ```

2. Export the connection string (async driver via `asyncpg`).

   ```bash
   export DATABASE_URL="postgresql+asyncpg://user:pass@localhost:5432/workflow"
   ```

3. Apply migrations (optional for the demo because tables are auto-created on startup). To manage schema changes via Alembic:

   ```bash
   alembic revision -m "create workflow tables"
   alembic upgrade head
   ```

   The generated revision can import `app.models` to create tables.

## Running the application

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Start the FastAPI + Socket.IO server with Uvicorn:

   ```bash
   uvicorn app.main:app --reload
   ```

   The API is served on <http://127.0.0.1:8000> by default and the Socket.IO server shares the same host.

## Example workflow payload

```json
{
  "name": "Sample workflow",
  "definition": {
    "tasks": [
      {"name": "Download data"},
      {"name": "Train model"},
      {"name": "Publish metrics"}
    ]
  }
}
```

Save the workflow with `POST /workflow/save`, capture the returned ID, then trigger it using `POST /workflow/start` with body `{"workflow_id": <id>}`. While the workflow runs, connect to Socket.IO to observe task updates.
