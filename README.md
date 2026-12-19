# FinTrack

FinTrack is an educational backend application for personal finance management, built with Python, Flask, and PostgreSQL.

**Backend MVP completed and verified.**

## Features

- User registration and login with hashed passwords.
- JWT authentication with access and refresh tokens.
- Creation, retrieval, renaming, and deletion of personal accounts.
- Deposits and withdrawals recorded as transactions.
- Current balance calculation from the opening balance and transaction history.
- Account ownership checks and protection against insufficient funds and simultaneous withdrawals.

## Technology Stack

- Python 3.14
- Flask and Flask-JWT-Extended
- PostgreSQL and psycopg
- SQLAlchemy ORM
- Alembic for database migrations
- python-dotenv for environment configuration

The application also includes basic Flask/Jinja2 pages at `/` and `/about`.

## Getting Started

The project was developed and verified using Python 3.14.4 and PostgreSQL 18.7 on Linux. The commands below use Bash and also work in WSL.

### 1. Clone the repository and install dependencies

```bash
git clone https://github.com/AntonDereviago/fintrack.git
cd fintrack
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### 2. Configure PostgreSQL

Make sure PostgreSQL is running. If the database and role have not been created, open a PostgreSQL administrative session (for example, `sudo -u postgres psql` on Linux) and execute the following SQL, replacing the example password with your own.

```sql
CREATE ROLE fintrack_user WITH LOGIN PASSWORD 'replace-with-your-local-password';
CREATE DATABASE fintrack_db OWNER fintrack_user;
```

Copy the example environment file.

```bash
cp .env.example .env
```

Set the connection settings in `.env` to match your local PostgreSQL installation and replace the placeholders.

| Variable | Purpose |
| --- | --- |
| `DB_HOST` | PostgreSQL host (default in the example is `127.0.0.1`) |
| `DB_PORT` | PostgreSQL port (example is `5432`) |
| `DB_NAME` | Database name |
| `DB_USER` | Database role |
| `DB_PASSWORD` | Database password |
| `FLASK_SECRET_KEY` | Flask application secret |
| `JWT_SECRET_KEY` | Secret used to sign JWTs |

Generate a separate random value for each application secret by running the following command twice and copying the results into `.env`.

```bash
python -c 'import secrets; print(secrets.token_hex(32))'
```

Keep the `.env` file and its credentials private.

### 3. Apply migrations and run the application

```bash
alembic upgrade head
flask --app fintrack:create_app run
```

The development server is available at `http://127.0.0.1:5000`.

## REST API

API requests with a body use JSON. Protected endpoints require a JWT in the `Authorization: Bearer <token>` header. Access tokens expire after 15 minutes, and refresh tokens expire after 7 days.

### Authentication

| Method | Endpoint | Purpose | Token | Success |
| --- | --- | --- | --- | --- |
| `POST` | `/api/auth/register` | Register a user | None | `201` |
| `POST` | `/api/auth/login` | Obtain access and refresh tokens | None | `200` |
| `GET` | `/api/auth/me` | Retrieve the current user | Access | `200` |
| `POST` | `/api/auth/refresh` | Obtain a new access token | Refresh | `200` |

Registration requires an email and a password of at least eight characters. A nickname is optional.

Login accepts `email` and `password`, and returns both tokens. The refresh endpoint accepts a refresh token in the authorization header and returns a new access token.

### Accounts

All account endpoints require an access token.

| Method | Endpoint | Purpose | Success |
| --- | --- | --- | --- |
| `GET` | `/api/accounts` | List the current user's accounts and balances | `200` |
| `POST` | `/api/accounts` | Create an account | `201` |
| `GET` | `/api/accounts/<id>` | Retrieve one account and its current balance | `200` |
| `PATCH` | `/api/accounts/<id>` | Rename an account | `200` |
| `DELETE` | `/api/accounts/<id>` | Delete an account without transactions | `204` |
| `POST` | `/api/accounts/<id>/deposit` | Create a deposit transaction | `201` |
| `POST` | `/api/accounts/<id>/withdraw` | Create a withdrawal transaction | `201` |

Account creation accepts `name` and an optional `opening_balance`. Renaming accepts `{"name":"Savings"}`, and both transaction endpoints accept a body such as `{"amount":"50.00"}`. Transaction responses include `id`, `account_id`, `type`, and `amount`. The account list returns an `accounts` array.

## Example Usage

With the development server running, register a user.

```bash
curl -X POST http://127.0.0.1:5000/api/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"demo@example.com","password":"DemoPass123","nickname":"Demo"}'
```

Log in to obtain the `access_token` and `refresh_token`.

```bash
curl -X POST http://127.0.0.1:5000/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"demo@example.com","password":"DemoPass123"}'
```

Copy the returned access token into a shell variable, then create an account with an opening balance of 1000.00.

```bash
ACCESS_TOKEN='paste-access-token-here'

curl -X POST http://127.0.0.1:5000/api/accounts \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"name":"Cash","opening_balance":"1000.00"}'
```

Set `ACCOUNT_ID` to the ID returned by the account creation request. Deposit 500.00 and withdraw 250.00.

```bash
ACCOUNT_ID='paste-account-id-here'

curl -X POST "http://127.0.0.1:5000/api/accounts/$ACCOUNT_ID/deposit" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"amount":"500.00"}'

curl -X POST "http://127.0.0.1:5000/api/accounts/$ACCOUNT_ID/withdraw" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"amount":"250.00"}'

curl "http://127.0.0.1:5000/api/accounts/$ACCOUNT_ID" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

For an account with ID 1, the final request returns the following data.

```json
{
  "id": 1,
  "name": "Cash",
  "opening_balance": "1000.00",
  "balance": "1250.00"
}
```

## Data Model and Business Rules

The database contains three main entities.

- **User** — stores authentication and profile data.
- **Account** — belongs to a user and stores its name and opening balance.
- **Transaction** — belongs to an account and records a positive deposit or withdrawal amount.

One user can own multiple accounts, and one account can contain multiple transactions.

```text
Current balance = opening balance + total deposits - total withdrawals
```

- Money is handled using Python `Decimal` and PostgreSQL `NUMERIC(18, 2)`. The API accepts monetary amounts as JSON strings with up to two decimal places and formats them with two decimal places in responses. The maximum stored opening balance or individual transaction amount is `9999999999999999.99`.
- Account names must be unique per user, non-empty, and at most 100 characters long. The opening balance defaults to zero and must be non-negative.
- The account update endpoint accepts only the `name` field. Deposit and withdrawal endpoints accept only the `amount` field, which must be strictly positive.
- Access to another user's account returns `404`, as does access to a missing account.
- Withdrawing more than the current balance returns `409`.
- Accounts with transaction history cannot be deleted. PostgreSQL enforces this rule with a foreign key using `ON DELETE RESTRICT`.
- Deposits and withdrawals acquire a database row lock on the account to keep concurrent operations consistent.

Common error status codes include `400` for invalid input, `401` for missing or expired authentication or invalid login credentials, `404` for inaccessible accounts, `409` for business-rule conflicts, and `422` for certain invalid JWTs.

## Project Structure

```text
fintrack/
  __init__.py          Application factory and blueprint registration
  config.py            Database connection configuration
  database.py          SQLAlchemy declarative base
  models.py            User, Account, and Transaction models
  auth/routes.py       Authentication API
  accounts/routes.py   Account and transaction API
  templates/           Basic web page templates
alembic/               Database migration scripts
requirements.txt       Python dependencies
.env.example           Environment configuration template
```

## Verification

The final development verification used Flask's test client with a real PostgreSQL server and an isolated schema that was removed after testing. All 106 checks passed.

| Area | Passed |
| --- | ---: |
| Alembic migrations and model consistency | 3/3 |
| JWT authentication | 22/22 |
| Access control | 16/16 |
| Account CRUD | 25/25 |
| Transactions and balances | 36/36 |
| Concurrent withdrawals | 4/4 |
| **Total** | **106/106** |

The concurrency check sent two simultaneous requests to withdraw 80.00 from an account containing 100.00. One request succeeded, the other returned `409 Conflict`, and the final balance was 20.00.

You can check the local migration state and registered routes using the following commands after setup.

```bash
alembic current
alembic check
flask --app fintrack:create_app routes
```

## Future Development

Transaction categories, transfers between accounts, budgeting, analytics, a financial dashboard, and a full user interface are outside the completed backend MVP.

## License

No license has been specified.

