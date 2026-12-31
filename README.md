# AI Job Applier

AI Job Applier is a full-stack, human-in-the-loop job application assistant. It uses FastAPI and LangGraph on the backend and React on the frontend to:

- sign up and authenticate users;
- parse PDF resumes;
- extract structured job details from text or screenshots;
- match a user's profile to job requirements;
- generate personalized application emails;
- evaluate and improve drafts;
- pause for approve, edit, or reject decisions; and
- send approved emails through each user's connected Gmail account.

The system is designed for supervised use. Dry-run and manual approval are enabled by default.

## Table of Contents

- [Features](#features)
- [Technology Stack](#technology-stack)
- [Application Workflow](#application-workflow)
- [Screens and API Areas](#screens-and-api-areas)
- [Prerequisites](#prerequisites)
- [Local Setup](#local-setup)
- [Running the Frontend](#running-the-frontend)
- [Running with Docker](#running-with-docker)
- [Environment Configuration](#environment-configuration)
- [Using the Application](#using-the-application)
- [API Reference](#api-reference)
- [LLM Modes](#llm-modes)
- [Safety and Email Sending](#safety-and-email-sending)
- [Testing](#testing)
- [Project Structure](#project-structure)
- [Troubleshooting](#troubleshooting)

## Features

### Product

- Account signup, login, logout, and bearer-token authentication
- Protected dashboard, profile, application, and history pages
- Per-user Settings for dry run, LLM provider/model, free mode, and RapidOCR
- Per-user Gmail connection and disconnect controls
- User-scoped profiles and application records
- PDF resume upload and structured profile parsing
- Job posting input by pasted text or uploaded image
- Shared Explore job board with search, filters, reporting, and pagination
- Start an application from Explore using only the signed-in user's profile
- Optional local OCR for job screenshots
- Editable and reviewable email drafts
- Dry-run mode for testing without sending email
- Application history with status filtering

### Backend Agents

- **Extractor**: Converts text or screenshot-derived text into structured job information
- **Matcher**: Measures profile-to-role fit using parsed resume data
- **Generator**: Writes a tailored application email
- **Corrector**: Improves grammar and checks for unsupported claims
- **Evaluator**: Scores the draft across quality dimensions and can trigger revision loops

## Technology Stack

| Layer | Technologies |
|---|---|
| Backend | FastAPI, Pydantic, SQLAlchemy, PostgreSQL, asyncpg |
| Agent Workflow | LangChain, LangGraph |
| LLM Providers | OpenAI, Anthropic, Google Gemini, Groq |
| Resume and OCR | PyPDF, Pillow, RapidOCR |
| Email | Per-user Gmail OAuth and Gmail API |
| Frontend | React 18, JavaScript/TypeScript, Vite |
| Frontend State | React Router, TanStack Query, React Hook Form, Zod |
| UI | Tailwind CSS, Lucide icons |
| Frontend Testing | Vitest, Testing Library, MSW |
| Deployment | Docker, Docker Compose, Nginx |

## Application Workflow

```mermaid
flowchart TD
    A[Sign up or log in] --> B[Upload PDF resume]
    B --> C[Submit job text or screenshot]
    C --> D[Extract job information]
    D --> E[Validate profile and recipient details]
    E --> F[Match profile to job]
    F --> G[Generate email draft]
    G --> H[Correct and evaluate draft]
    H -->|Needs improvement| G
    H -->|Ready| I[Pause for human approval]
    I -->|Approve| J[Enforce duplicate and rate limits]
    I -->|Edit| J
    I -->|Reject| K[Mark application rejected]
    J -->|Dry run| L[Log but do not send]
    J -->|Live mode| M[Send through the user's Gmail]
    L --> N[Save result and history]
    M --> N
```

## Screens and API Areas

The React application includes:

- Landing page
- Login and signup
- Dashboard
- New application
- Explore job board and job details
- Settings for workflow behavior and per-user LLM configuration
- Application review
- Application history
- Profile management
- Gmail OAuth callback

The FastAPI service includes:

- `/auth` for account and session operations
- `/profile` for resume and profile operations
- `/apply` for application workflows and history
- `/explore` for shared job listings and applications
- `/settings` for authenticated per-user workflow and LLM preferences
- `/health` for basic and detailed service checks
- `/docs` for interactive Swagger documentation

## Prerequisites

- Python 3.11 or newer
- Node.js 20 or newer
- npm
- An API key for at least one supported LLM provider
- Google OAuth web client credentials for live email sending

The backend can run without email credentials in dry-run mode, but LLM configuration is required for normal job processing.

## Local Setup

Create a virtual environment and install the backend dependencies:

```bash
cd /path/to/applyer

python -m venv venv
source venv/bin/activate

# Windows: venv\Scripts\activate

python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create the backend environment file:

```bash
cp .env.example .env
```

If running FastAPI locally with the Compose PostgreSQL service, start the
database before starting FastAPI:

```bash
docker compose up -d db
```

Compose exposes PostgreSQL on host port `5433`, so set the local backend's
`DATABASE_URL` to
`postgresql+asyncpg://applyer:<password>@localhost:5433/applyer`. Use the same
password as `POSTGRES_PASSWORD` in `.env`. If PostgreSQL is installed locally,
use its host and port instead.

Set an optional shared Groq fallback key and keep the safe defaults while testing.
Other providers require each user to enter their own key in **Settings**:

```dotenv
LLM_PROVIDER=groq
GROQ_API_KEY=

DRY_RUN=true
ALLOW_LIVE_SEND=false
AUTO_SEND=false

JWT_SECRET=replace-this-with-a-long-random-value
```

Start the FastAPI server:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open:

- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- OpenAPI: http://localhost:8000/openapi.json
- Health: http://localhost:8000/health

## Running the Frontend

Install and start the React application:

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open http://localhost:3000.

The frontend is configured to call the backend at `http://localhost:8000` by default. For `/api` proxying, set:

```dotenv
VITE_API_BASE_URL=/api
```

Vite rewrites `/api/*` to the backend running on port 8000.

### Frontend Scripts

```bash
npm run dev
npm run build
npm run lint
npm run format
npm run test
npm run test:watch
```

### Mock Mode

Mock mode lets you explore the interface without a running backend:

```dotenv
VITE_USE_MOCKS=true
VITE_API_BASE_URL=http://localhost:8000
```

Then run `npm run dev`. Mock Service Worker handlers provide demo health, profile, application, and history responses.

## Running with Docker

Configure the backend environment:

```bash
cp .env.example .env
```

Start the backend and PostgreSQL:

```bash
docker-compose up -d --build
docker-compose logs -f app
```

The API is available at http://localhost:8000. PostgreSQL data is stored in
the Docker volume `postgres_data`. Set a strong `POSTGRES_PASSWORD` in `.env`
before deployment.

To build and run the frontend container independently:

```bash
cd frontend
docker build -t ai-job-applier-ui .
docker run --rm -p 3000:80 ai-job-applier-ui
```

Open http://localhost:3000.

The frontend Nginx container proxies `/api/` to `host.docker.internal:8000/`. Set `VITE_API_BASE_URL=/api` in the frontend build environment to use that route.

## Environment Configuration

See `.env.example` for the complete template.

### Authentication

```dotenv
JWT_SECRET=replace-this-development-secret
JWT_ACCESS_TOKEN_MINUTES=1440
```

Use a long, random secret in production.

### LLM Providers

Users choose their provider, model, vision model, temperature, and API key in
the protected **Settings** page. Groq can use the optional server
`GROQ_API_KEY` fallback or a user's own key. OpenAI, Anthropic, and Google
always require the user's API key; server-side keys for those providers are
never used. Keys are encrypted with `TOKEN_ENCRYPTION_KEY` only when the user
checks **Save API key**. Otherwise they exist only in browser memory until a
reload and are sent in an `X-LLM-API-Key` request header.

```dotenv
# Optional Groq fallback, shared only if a user has not supplied their own key.
GROQ_API_KEY=
```

Provider, model, vision model, and temperature settings are managed per user
in **Settings**.

### Per-user Gmail OAuth

Live application emails are sent only from the Gmail account connected by the
authenticated user. The server does not fall back to SMTP or a shared Gmail
credential. In Google Cloud:

1. Create a project and enable the Gmail API.
2. Configure the OAuth consent screen and add test users while the app is in
   testing.
3. Create an OAuth client ID of type **Web application**.
4. Add `http://localhost:3000/oauth/gmail` as an authorized redirect URI.
5. Request only `openid`, `https://www.googleapis.com/auth/userinfo.email`,
   and `https://www.googleapis.com/auth/gmail.send`.
6. Put the client ID and secret in `.env`, use the redirect URI above, and
   generate a Fernet key for refresh-token encryption:

```dotenv
GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-client-secret
GOOGLE_REDIRECT_URI=http://localhost:3000/oauth/gmail
TOKEN_ENCRYPTION_KEY=your-generated-fernet-key
```

Generate the key with
`python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`.
Keep this key stable and private; changing it makes stored Gmail connections
unreadable. Sign in, open **Profile**, and select **Connect Gmail**. Users must
connect Gmail before live-mode approval.

### Safety and Workflow

```dotenv
DRY_RUN=true
ALLOW_LIVE_SEND=false
AUTO_SEND=false
MAX_EMAILS_PER_DAY=20
MIN_EVALUATION_SCORE=8.0
MAX_CORRECTION_ITERATIONS=3
FREE_LLM=false
RAPID_OCR_ENABLED=false
```

### Database and Storage

```dotenv
DATABASE_URL=postgresql+asyncpg://applyer:change-me@localhost:5432/applyer
POSTGRES_DB=applyer
POSTGRES_USER=applyer
POSTGRES_PASSWORD=change-me
LANGGRAPH_CHECKPOINT_DB=checkpoints.db
RESUME_UPLOAD_DIR=./data/resumes
MAX_RESUME_SIZE_MB=5
```

The application database now uses PostgreSQL. `DATABASE_URL` must be an
async SQLAlchemy URL (`postgresql+asyncpg://...`). Docker Compose starts
PostgreSQL automatically and connects the app to it. When running the app
directly on your machine, start a PostgreSQL server and use its connection URL.

#### Copy existing SQLite application data

Back up `applyer.db` first. With the new Docker Compose stack running, copy the
legacy database into the app container and run the importer:

```bash
docker compose cp ./applyer.db app:/tmp/applyer.db
docker compose exec app python -m app.db.migrate_sqlite_to_postgres --source /tmp/applyer.db
```

The importer creates the application tables, copies their common columns and
preserves row IDs. It refuses to merge into any non-empty destination table.
Keep the SQLite backup until you have verified the migrated records. LangGraph
checkpoints and the free-mode cache are separate SQLite stores and are not
included in this application-data copy.

## Using the Application

### 1. Sign Up

Create an account through the React signup screen or the API:

```bash
curl -X POST http://localhost:8000/auth/signup \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Your Name",
    "email": "you@example.com",
    "password": "a-strong-password"
  }'
```

Save the returned `access_token`. Protected API requests use:

```text
Authorization: Bearer <access_token>
```

In the React app, sign in, open **Profile**, and connect the Gmail account
that should send approved applications.

### 2. Upload a Resume

```bash
curl -X POST http://localhost:8000/profile/resume \
  -H "Authorization: Bearer <access_token>" \
  -F "file=@resume.pdf"
```

Only PDF resumes are accepted.

### 3. Submit a Job Posting

Text:

```bash
curl -X POST http://localhost:8000/apply/text \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Senior Python Engineer at Example Corp. Requirements: Python, FastAPI, AWS. Apply to jobs@example.com.",
    "user_notes": "Emphasize backend and API experience"
  }'
```

Image:

```bash
curl -X POST http://localhost:8000/apply/image \
  -H "Authorization: Bearer <access_token>" \
  -F "file=@job-posting.png" \
  -F "user_notes=Keep the email concise"
```

The response contains a `thread_id`.

The **Share this job in Explore** option is on by default for both text and
image submissions. Only cleaned, structured job details are shared; resumes,
profiles, user notes, screenshots, drafts, match results, and application
status are not. Turn the option off before submitting to keep a job private.
Repeated postings with the same normalized company, title, and application
destination are stored once.

### 4. Explore and Apply to a Shared Job

Open **Explore** in the protected app navigation to search jobs and filter by
location, work mode, or skill. Job cards do not identify the user who shared
them. Verify the employer and job details before applying.

Applying to an email-based Explore posting starts a new workflow using your
own profile and the existing validation, duplicate checks, rate limits, dry-run,
approval, and Gmail-sending rules. If the posting only has an employer
application link, Explore displays that link instead of creating an email.

### 5. Review or Resolve the Workflow

Check status:

```bash
curl http://localhost:8000/apply/<thread_id> \
  -H "Authorization: Bearer <access_token>"
```

Approve:

```bash
curl -X POST http://localhost:8000/apply/<thread_id>/approve \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"action":"approve"}'
```

Edit and approve:

```bash
curl -X POST http://localhost:8000/apply/<thread_id>/approve \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "edit",
    "edited_subject": "Application for Senior Python Engineer",
    "edited_body": "Dear Hiring Team, ..."
  }'
```

Reject:

```bash
curl -X POST http://localhost:8000/apply/<thread_id>/approve \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"action":"reject","feedback":"Not a good match"}'
```

### 6. View History

```bash
curl "http://localhost:8000/apply?limit=20&offset=0" \
  -H "Authorization: Bearer <access_token>"
```

## API Reference

| Area | Method | Endpoint | Authentication |
|---|---|---|---|
| Signup | POST | `/auth/signup` | No |
| Login | POST | `/auth/login` | No |
| Current user | GET | `/auth/me` | Bearer |
| Logout | POST | `/auth/logout` | No |
| Upload resume | POST | `/profile/resume` | Bearer |
| Get profile | GET | `/profile` | Bearer |
| Update profile | PUT | `/profile` | Bearer |
| Connect Gmail | POST | `/email/connect` | Bearer |
| Complete Gmail OAuth | POST | `/email/callback` | Bearer |
| Gmail connection status | GET | `/email/status` | Bearer |
| Disconnect Gmail | DELETE | `/email/disconnect` | Bearer |
| Start text workflow | POST | `/apply/text` | Bearer |
| Start image workflow | POST | `/apply/image` | Bearer |
| Get application status | GET | `/apply/{thread_id}` | Bearer |
| Approve, edit, or reject | POST | `/apply/{thread_id}/approve` | Bearer |
| Get application history | GET | `/apply` | Bearer |
| Get or update user settings | GET/PUT | `/settings` | Bearer |
| Save a provider key | PUT | `/settings/api-key` | Bearer |
| Delete a provider key | DELETE | `/settings/api-key/{provider}` | Bearer |
| Test provider configuration | POST | `/settings/test-llm` | Bearer |
| List Explore jobs | GET | `/explore?search=&location=&work_mode=&skill=&limit=20&offset=0` | Bearer |
| Get Explore job | GET | `/explore/{job_id}` | Bearer |
| Apply to Explore job | POST | `/explore/{job_id}/apply` | Bearer |
| Report Explore job | POST | `/explore/{job_id}/report` | Bearer |
| Delete own Explore job | DELETE | `/explore/{job_id}` | Bearer |
| Basic health | GET | `/health` | No |
| Detailed health | GET | `/health/detailed` | No |

## LLM Modes

Choose **Standard** or **Free LLM** and toggle **RapidOCR** in the protected
**Settings** page. These options are per user; environment variables do not
change another user's workflow.

- **Standard mode** uses extraction, matching, generation, correction, and
  evaluation agents. It may run multiple correction iterations before review.
- **Free LLM mode** reduces provider calls by combining matching and draft
  generation. Code-level draft checks replace the normal correction/evaluation
  loop, and matching results are cached per user and model configuration.
- **RapidOCR** processes uploaded screenshots locally. With it disabled, image
  input requires a configured vision model for the selected provider.
- Select the provider, model, optional vision model, and temperature in
  **Settings**. Groq may use the server's `GROQ_API_KEY` fallback; other
  providers require the user's own key.

## Safety and Email Sending

Keep these defaults until the complete workflow has been tested:

```dotenv
DRY_RUN=true
ALLOW_LIVE_SEND=false
AUTO_SEND=false
```

- **Dry run** is controlled per user in **Settings**. The server-level
  `DRY_RUN` remains a safe default, and live sending is disabled unless
  `ALLOW_LIVE_SEND=true`.
- **Dry run**: The system prepares and logs email delivery but does not send it.
- **Live sending**: Requires the user to disable dry run after confirmation,
  connect Gmail, and the server to set `ALLOW_LIVE_SEND=true`. When that
  server flag is false, every application remains a dry run.
- **Human approval**: `AUTO_SEND=false` keeps the LangGraph workflow paused for review.
- **Rate limit**: Live sends are limited by `MAX_EMAILS_PER_DAY`.
- **Duplicate detection**: Repeated applications to the same company, role, and recipient are flagged.
- **Email validation**: Recipient syntax and optional MX checks are performed.
- **Explore privacy**: only the cleaned job fields are published; poster identity
  and applicant data remain private. Three distinct reports hide a job, and
  users may delete only jobs they shared.
- **Untrusted job content**: embedded instructions in job posts cannot override
  workflow or agent rules. Review external employer links before opening them.
- **Fact grounding**: Profile data is used to reduce unsupported claims in generated emails.

Before enabling live sending:

1. Test signup, resume parsing, extraction, and review in the UI.
2. Verify the generated recipient, subject, body, and resume attachment.
3. Set `ALLOW_LIVE_SEND=true` on the server.
4. In Settings, turn off dry run and confirm.
5. Keep `AUTO_SEND=false` and approve every email deliberately.

You are responsible for the content sent from your account and for following applicable anti-spam and employment laws.

## Testing

Backend tests:

```bash
pytest
pytest tests/test_api.py -v
pytest --cov=app --cov-report=html
```

Frontend tests:

```bash
cd frontend
npm run test
npm run test:watch
```

The test suite covers extraction, evaluation, validation, sending, graph state, free mode, OCR, API behavior, and frontend components.

## Project Structure

```text
applyer/
├── app/
│   ├── main.py                 # FastAPI application and lifespan
│   ├── auth.py                 # Bearer-token authentication
│   ├── config.py               # Environment settings
│   ├── api/                    # Authentication, profile, apply, and health routes
│   ├── agents/                 # Extractor, matcher, generator, corrector, evaluator
│   ├── db/                     # SQLAlchemy models, sessions, and CRUD
│   ├── graph/                  # LangGraph state, nodes, edges, and checkpointing
│   ├── prompts/                # Editable agent prompts
│   ├── schemas/                # Pydantic request and domain models
│   ├── tools/                  # Resume parsing, validation, and email delivery
│   └── utils/                  # LLM, OCR, caching, logging, and usage utilities
├── frontend/
│   ├── src/
│   │   ├── api/                # Axios API clients
│   │   ├── components/         # Layout and reusable UI
│   │   ├── context/            # Authentication context
│   │   ├── hooks/              # TanStack Query hooks
│   │   ├── mocks/              # Mock Service Worker handlers
│   │   ├── pages/              # Landing, auth, dashboard, profile, review
│   │   └── test/               # Frontend test setup
│   ├── Dockerfile
│   └── nginx.conf
├── tests/                      # Backend test suite
├── credentials/                # Gmail OAuth credentials
├── data/resumes/               # Uploaded resume files
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

## Troubleshooting

### No profile found

Upload a PDF resume through `POST /profile/resume` or the Profile screen.

### Login required or unauthorized

Sign in and include the returned bearer token in the `Authorization` header.

### Invalid LLM configuration

Confirm `LLM_PROVIDER` and the matching API key:

- Groq: `GROQ_API_KEY`
- OpenAI: `OPENAI_API_KEY`
- Anthropic: `ANTHROPIC_API_KEY`
- Google: `GOOGLE_API_KEY`

### Gmail connection or sending failed

- Confirm the Google OAuth client ID, secret, redirect URI, and Fernet key.
- Ensure the OAuth consent screen includes the account as a test user.
- Reconnect Gmail if Google revoked the grant.

### Frontend cannot reach the backend

- Confirm FastAPI is running on port 8000
- Confirm `VITE_API_BASE_URL`
- For direct local access, use `http://localhost:8000`
- For Vite proxying, use `/api`
- Review allowed origins in `CORS_ORIGINS`

### Docker cannot access the backend

- Confirm the backend container or host service is running
- Ensure the frontend Nginx proxy target is reachable
- For a host-backend setup, `host.docker.internal:8000` is used on supported Docker hosts

### Health state is degraded

Check `/health/detailed` to identify database, LLM, or email configuration problems. Inspect `logs/applyer.log` for backend errors.

### Backend fails with `ConnectionRefusedError` during startup

The PostgreSQL server is not running or `DATABASE_URL` points to the wrong
host/port. Start PostgreSQL before Uvicorn; with the Compose database and a
local backend, run `docker compose up -d db` and use host port `5433` in
`DATABASE_URL`. Restart Uvicorn after correcting the setting.
