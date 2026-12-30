# ConnectDrive

ConnectDrive is a multi-tenant customer engagement platform for managing audiences and delivering campaigns across email, web push, in-app messages, and SMS.

The repository contains:

- `frontend/`: Next.js customer-facing site and dashboard
- `backend/`: FastAPI REST API, authentication, workers, integrations, and PostgreSQL models

## Features

- Organizations, applications, members, roles, and API keys
- Email/password authentication, Google OAuth, email verification, and password reset
- Contact management, identities, tags, and subscriptions
- Segments with configurable rules
- Email, web push, in-app, and SMS delivery integrations
- Campaign creation, scheduling, execution, analytics, and delivery attempts
- Event tracking, event definitions, templates, and webhooks
- Web push service-worker support and VAPID configuration
- Resend and VeevoTech webhook handling
- Protected dashboard routes and cookie-based authenticated sessions

## Technology Stack

### Frontend

- Next.js 16 App Router
- React 19
- TypeScript
- Tailwind CSS 4
- Axios
- TanStack React Query
- React Hook Form
- Zod
- Recharts
- Lucide React

### Backend

- Python 3
- FastAPI
- SQLAlchemy 2
- PostgreSQL
- AsyncPG-compatible PostgreSQL driver through `psycopg`
- Alembic migrations
- Pydantic Settings
- JWT, CSRF, and HTTP-only cookie authentication
- Argon2 password hashing
- Pytest and pytest-asyncio
- Uvicorn

## Repository Structure

```text
ConnectDrive/
├── frontend/
│   ├── public/
│   └── src/
│       ├── app/                 # Public, auth, and dashboard routes
│       ├── components/          # Reusable UI and page components
│       ├── services/            # Frontend API service modules
│       ├── lib/                 # Axios client and shared utilities
│       └── types/               # Shared TypeScript types
├── backend/
│   ├── app/
│   │   ├── core/                # Configuration, security, auth, and rate limiting
│   │   ├── db/                  # SQLAlchemy engine and dependencies
│   │   ├── models/              # Database models
│   │   ├── routers/             # FastAPI route modules
│   │   ├── schemas/             # Pydantic request and response schemas
│   │   ├── services/            # Business logic and provider integrations
│   │   └── workers/             # Background campaign processing
│   ├── alembic/                 # Database migrations
│   ├── tests/                   # Backend test suite
│   ├── run_server.py            # Windows-compatible local server launcher
│   └── requirements.txt
└── README.md
```

## Prerequisites

Install the following before running locally:

- Node.js 20 or newer
- npm
- Python 3.11 or newer
- PostgreSQL 14 or newer
- Git

You will also need provider credentials if you want to test email, SMS, web push, or Google OAuth integrations.

## Local Setup

The frontend and backend run as separate applications.

### 1. Clone and enter the repository

```bash
git clone https://github.com/fatimaashar666-web/ConnectDrive.git
cd ConnectDrive
```

### 2. Configure PostgreSQL

Create a local PostgreSQL database:

```sql
CREATE DATABASE connectdrive;
```

Replace the example password in the environment files with your PostgreSQL credentials.

### 3. Configure the backend

```bash
cd backend
python -m venv venv
```

Activate the virtual environment on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Activate it on macOS or Linux:

```bash
source venv/bin/activate
```

Install dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create the backend environment file:

```bash
# Windows PowerShell
Copy-Item .env.example .env

# macOS/Linux
cp .env.example .env
```

The required database and application values are:

```env
DATABASE_URL=postgresql+psycopg://postgres:your-password@localhost:5432/connectdrive
SECRET_KEY=replace-with-a-long-random-secret
JWT_SECRET_KEY=replace-with-a-long-random-secret
FRONTEND_URL=http://localhost:3000
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

Generate separate random secrets for `SECRET_KEY` and `JWT_SECRET_KEY`. Do not reuse them or commit `.env`.

Apply database migrations:

```bash
alembic upgrade head
```

Start the backend:

```bash
python run_server.py
```

The API will be available at:

- API root: `http://localhost:8000`
- API base: `http://localhost:8000/api/v1`
- Health check: `http://localhost:8000/health`
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### 4. Configure the frontend

Open a second terminal:

```bash
cd frontend
npm install
```

Create the frontend environment file:

```bash
# Windows PowerShell
Copy-Item .env.example .env.local

# macOS/Linux
cp .env.example .env.local
```

The default local value is:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

Start the frontend:

```bash
npm run dev
```

Open `http://localhost:3000`.

## Environment Variables

### Frontend Variables

| Variable | Description |
| --- | --- |
| `NEXT_PUBLIC_API_URL` | FastAPI base URL, including `/api/v1` |
| `NEXT_PUBLIC_IN_APP_API_KEY` | Public app API key for in-app SDK testing |
| `NEXT_PUBLIC_IN_APP_EXTERNAL_ID` | Test external identity used by SDK integration screens |
| `NEXT_PUBLIC_IN_APP_SDK_URL` | URL for the embeddable browser SDK |

### Backend Variables

| Variable | Description |
| --- | --- |
| `DATABASE_URL` | PostgreSQL SQLAlchemy connection URL |
| `SECRET_KEY` | Application secret used for secure operations |
| `JWT_SECRET_KEY` | Secret used to sign access and refresh tokens |
| `JWT_ALGORITHM` | JWT signing algorithm; default: `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access-token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh-token lifetime |
| `FRONTEND_URL` | Public frontend URL |
| `BACKEND_URL` | Public backend URL |
| `CORS_ORIGINS` | Comma-separated origins allowed by CORS |
| `COOKIE_SECURE` | Sets secure cookies; use `true` behind HTTPS |
| `COOKIE_SAMESITE` | Cookie SameSite policy: `lax`, `strict`, or `none` |
| `COOKIE_DOMAIN` | Optional cookie domain |
| `CAMPAIGN_WORKER_ENABLED` | Enables the built-in campaign worker at startup |

### Email

| Variable | Description |
| --- | --- |
| `EMAIL_PROVIDER` | Email provider selection |
| `RESEND_API_KEY` | Resend API key |
| `RESEND_WEBHOOK_SECRET` | Secret used to verify Resend webhooks |
| `EMAIL_FROM` | Sender name and address |
| `ALLOW_TEST_IDENTITY_VERIFICATION` | Enables test identity verification behavior |

### Google OAuth

| Variable | Description |
| --- | --- |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | Google OAuth client secret |
| `GOOGLE_REDIRECT_URI` | Backend callback URL |

### Web Push

| Variable | Description |
| --- | --- |
| `PUSH_PROVIDER` | Web push provider; default: `webpush` |
| `WEB_PUSH_VAPID_PUBLIC_KEY` | VAPID public key |
| `WEB_PUSH_VAPID_PRIVATE_KEY` | Path to the VAPID private key or configured key value |
| `WEB_PUSH_VAPID_SUBJECT` | VAPID subject, usually `mailto:...` |
| `WEB_PUSH_ENCRYPTION_KEY` | Key used for web push subscription encryption |

### SMS

| Variable | Description |
| --- | --- |
| `SMS_PROVIDER` | SMS provider selection |
| `VEEVO_SMS_BASE_URL` | VeevoTech API base URL |
| `VEEVO_SMS_API_KEY` | VeevoTech API key |
| `VEEVO_SMS_SENDER` | Optional sender ID |
| `VEEVO_SMS_WEBHOOK_SECRET` | Secret used to verify VeevoTech webhooks |

## Database and Migrations

Create or update the database schema:

```bash
cd backend
alembic upgrade head
```

Create a migration after changing SQLAlchemy models:

```bash
alembic revision --autogenerate -m "describe the change"
```

Review the generated file under `backend/alembic/versions/` before applying it.

## Frontend Scripts

Run all frontend commands from `frontend/`:

| Command | Purpose |
| --- | --- |
| `npm run dev` | Start the Next.js development server |
| `npm run build` | Create a production build |
| `npm run start` | Serve the production build |
| `npm run lint` | Run ESLint |

## Backend Testing

Run backend tests from `backend/`:

```bash
pytest
```

Run a focused test file:

```bash
pytest tests/test_auth_api.py
```

Tests use the application database engine and can depend on a reachable PostgreSQL database. Configure `DATABASE_URL` before running them.

## API Overview

The API is organized under `/api/v1` and includes:

| Area | Description |
| --- | --- |
| `/auth` | Registration, login, refresh, logout, verification, password reset, and OAuth |
| `/users` | Current-user profile operations |
| `/organizations` | Organization management |
| `/organizations/{id}/members` | Organization membership and invitations |
| `/apps` | Applications/workspaces |
| `/api-keys` | API-key management |
| `/contacts` | Audience contact management |
| `/contact-identities` | Contact identity and verification management |
| `/tags` | Audience tags |
| `/subscriptions` | Contact subscriptions |
| `/segments` | Segment definitions and rules |
| `/templates` | Reusable message templates |
| `/campaigns` | Campaign management and analytics |
| `/campaign-runs` | Campaign execution records |
| `/events` | Incoming event tracking |
| `/event-definitions` | Event schemas and definitions |
| `/webhooks` | Outbound and provider webhook handling |
| `/web-push` | Web push subscriptions and delivery |
| `/sdk` | SDK and in-app messaging endpoints |

Use Swagger UI at `http://localhost:8000/docs` for the complete interactive endpoint reference.

## Authentication and Security

- Authenticated browser requests use secure cookie transport.
- Access and refresh tokens are cookie-based.
- Write requests require the matching CSRF token.
- Protected Next.js routes are guarded by `frontend/src/proxy.ts`.
- The backend applies CORS restrictions based on `CORS_ORIGINS` or `FRONTEND_URL`.
- Production deployments must use HTTPS and set `COOKIE_SECURE=true`.
- When the frontend and backend use different domains, configure cookie domain, SameSite, CORS, and OAuth callback values consistently.

## Campaign Worker

The campaign worker can run inside the FastAPI process:

```env
CAMPAIGN_WORKER_ENABLED=true
```

When disabled, campaign processing must be started or scheduled separately for production. Ensure scheduled worker processes do not run duplicate workers.

## Production Deployment

### Production Frontend

1. Set `NEXT_PUBLIC_API_URL` to the public backend `/api/v1` URL.
2. Build and start the application:

   ```bash
   cd frontend
   npm ci
   npm run build
   npm run start
   ```

### Production Backend

1. Configure PostgreSQL and all required provider secrets.
2. Set `FRONTEND_URL`, `CORS_ORIGINS`, `BACKEND_URL`, and OAuth callback URLs to production origins.
3. Set `COOKIE_SECURE=true`.
4. Apply migrations:

   ```bash
   cd backend
   alembic upgrade head
   ```

5. Run FastAPI behind an HTTPS reverse proxy or process manager:

   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

For production, use a process supervisor and configure campaign worker capacity separately from the web API if needed.

## Troubleshooting

### Frontend redirects protected routes to login

- Confirm the `access_token` cookie exists.
- Confirm `NEXT_PUBLIC_API_URL` includes `/api/v1`.
- Confirm `CORS_ORIGINS` includes the frontend origin.
- Confirm the backend `/users/profile` endpoint is reachable.

### CORS or cookie login failures

- Use matching frontend and backend origins.
- Set `COOKIE_SECURE=false` for local HTTP development.
- Set `COOKIE_SECURE=true` in production HTTPS environments.
- Configure `COOKIE_SAMESITE` and `COOKIE_DOMAIN` correctly when using separate domains.

### Database connection errors

- Confirm PostgreSQL is running.
- Confirm the database exists.
- Confirm `DATABASE_URL` host, port, credentials, and database name are correct.
- Run `alembic upgrade head` after the database is available.

### Email, push, or SMS delivery is not working

- Confirm the matching provider environment variables are set.
- Use real provider credentials outside local testing.
- Confirm webhook secrets and callback URLs are configured.
- Check provider webhook endpoints and backend logs.

## License

No license has been specified for this repository.
