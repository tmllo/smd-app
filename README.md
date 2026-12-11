# smd-app

Personal finance ledger for the command line: balances, spending and monthly reports from a CSV file.

## Run it

    uv run ledger balance
    uv run ledger spending

## Run it with Docker

The API, a PostgreSQL database and the web page, all with one command:

    cp .env.example .env        # then choose your own POSTGRES_PASSWORD in .env
    docker compose up --build

- The page: http://localhost:8080 (nginx serving `frontend/`). Use `localhost`, not `127.0.0.1`: the API only allows `http://localhost:8080` (CORS).
- The API: http://localhost:8000/api (docs at http://localhost:8000/docs)

The database starts empty. To load the CSV file into it, from your laptop (use the password of your `.env`):

    DATABASE_URL=postgresql://ledger:<password>@localhost:5432/ledger uv run ledger import

The data is kept in the volume `pgdata`, so it survives `docker compose down`; `docker compose down -v` deletes it.

Ports 8000, 8080 and 5432 must be free: stop any `fastapi dev`, `http.server` or local PostgreSQL first.

## Roadmap

- Monthly report of income and spending
- A database instead of a CSV file
- A web API and a dashboard

## Author

tmllo

## AI use

I used an AI assistant (Claude) to help me write the code for Checkpoint 3: the API, the storage changes, the tests and the CI workflow. The main request was to build the REST API with tests and CI following the course labs, in the style of the existing ledger code. I reviewed the code myself, ran the tests and checked that the app works.

For Checkpoint 4 I used Claude again, to apply the code of Lab 10 (the web page in `frontend/` and CORS in the API, with its tests) and Lab 11 (settings from environment variables, the Dockerfile, `compose.yaml` and the PostgreSQL driver), complete the TODOs of both labs, and write the README section on Docker. The main request was to follow the labs exactly and keep the code simple. I went through every change and ran the tests and Ruff.
