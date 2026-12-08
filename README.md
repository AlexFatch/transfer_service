# Wiremit Transfers Service (Graduate Trainee Practical)

First version of Wiremit's USD transfers service built with **Python**, **FastAPI**, and **PostgreSQL**.

## Focus & Assumptions
- **Focus area:** Backend API design, exact decimal fee calculation, PostgreSQL schema/constraints/queries, and automated tests.
- **Fee rules:** 3% of the transfer amount with a USD 2.00 minimum, rounded half-up to two decimal places (`Decimal` / `NUMERIC(12, 2)`), for transfer amounts between USD 10.00 and USD 1,000.00.
- **Request body fields:** Accepts the brief's `customerId` and `recipientId` fields, plus `customer_id` and `recipient_id` for convenience.
- **Monthly volume query (`queries.sql`):** Query (b) aggregates all transfers for the current calendar month, including PENDING, PAID, FAILED and CANCELLED records.
- **Local Docker note:** Local Docker Desktop execution was constrained on older personal laptops/OS builds, so `Dockerfile`, `docker-compose.yml`, and GitHub Actions CI are configured and verified in CI while local testing also ran directly against PostgreSQL.

## How to Start the Service

### Option A: With Docker Compose
1. Copy the example environment file:
   ```bash
   cp .env.example .env
   ```
2. Start the API and PostgreSQL:
   ```bash
   docker compose up --build
   ```
3. Open `http://localhost:8000/docs` for the interactive API documentation.

The database is initialized from `schema.sql` on the first Docker volume creation.

### Option B: Run Locally
1. Create a virtual environment and install dependencies:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Start PostgreSQL and load the schema:
   ```bash
   createdb wiremit
   psql -d wiremit -f schema.sql
   ```
3. Set the database environment variables (or copy `.env.example` to `.env`) and start the API:
   ```bash
   export DB_HOST=localhost DB_PORT=5432 DB_NAME=wiremit DB_USER=wiremit DB_PASSWORD=wiremit
   uvicorn main:app --reload
   ```

## Run Tests
```bash
pytest -v
```

The test suite uses FastAPI's test client with an isolated in-memory database fake, so it does not require PostgreSQL to run. The GitHub Actions workflow loads `schema.sql` into PostgreSQL and runs the same tests.

## Useful SQL
```bash
psql "$DATABASE_URL" -f queries.sql
```

## What I Would Do Next
- Add authentication and authorization around customer and transfer operations.
- Add database integration tests and a migration tool for safe schema evolution.
- Add idempotency support for transfer creation and stronger concurrency controls.