# AI Job Applier

AI Job Applier is a full-stack, human-in-the-loop job application assistant. It uses FastAPI and LangGraph on the backend and React on the frontend to:

- sign up and authenticate users;
- parse PDF resumes;
- extract structured job details from text or screenshots;
- match a user's profile to job requirements;
- generate personalized application emails;
- evaluate and improve drafts;
- pause for approve, edit, or reject decisions; and
- optionally send approved emails through SMTP or Gmail API.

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
- User-scoped profiles and application records
- PDF resume upload and structured profile parsing
- Job posting input by pasted text or uploaded image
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
| Backend | FastAPI, Pydantic, SQLAlchemy, SQLite, aiOSQLite |
| Agent Workflow | LangChain, LangGraph |
| LLM Providers | OpenAI, Anthropic, Google Gemini, Groq |
| Resume and OCR | PyPDF, Pillow, RapidOCR |
| Email | SMTP, Gmail API |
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
    J -->|Live mode| M[Send through SMTP or Gmail]
    L --> N[Save result and history]
    M --> N
```

## Screens and API Areas

The React application includes:

- Landing page
- Login and signup
- Dashboard
- New application
- Application review
- Application history
- Profile management

The FastAPI service includes:

- `/auth` for account and session operations
- `/profile` for resume and profile operations
- `/apply` for application workflows and history
- `/health` for basic and detailed service checks
- `/docs` for interactive Swagger documentation

## Prerequisites

- Python 3.11 or newer
- Node.js 20 or newer
- npm
- An API key for at least one supported LLM provider
- A Gmail App Password or Gmail OAuth credentials for live email sending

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

Set at least one provider and keep the safe defaults while testing:

```dotenv
LLM_PROVIDER=groq
GROQ_API_KEY=your-groq-api-key

DRY_RUN=true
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

Start the backend:

```bash
docker-compose up -d --build
docker-compose logs -f app
```

The API is available at http://localhost:8000.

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

Choose one provider:

```dotenv
# OpenAI
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...

# Anthropic
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...

# Google Gemini
LLM_PROVIDER=google
GOOGLE_API_KEY=...

# Groq
LLM_PROVIDER=groq
GROQ_API_KEY=gsk-...
```

Provider, model, vision model, and temperature settings are also configurable in `.env`.

### Email Through SMTP

For Gmail, enable 2-Step Verification and create a Google App Password:

```dotenv
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=you@gmail.com
SMTP_APP_PASSWORD=your-16-character-app-password
FROM_EMAIL=you@gmail.com
FROM_NAME=Your Name
```

Do not use the account's normal password.

### Email Through Gmail API

```dotenv
USE_GMAIL_API=true
GMAIL_CREDENTIALS_PATH=credentials/gmail_credentials.json
GMAIL_TOKEN_PATH=credentials/gmail_token.json
```

Place OAuth credential files in `credentials/`.

### Safety and Workflow

```dotenv
DRY_RUN=true
AUTO_SEND=false
MAX_EMAILS_PER_DAY=20
MIN_EVALUATION_SCORE=8.0
MAX_CORRECTION_ITERATIONS=3
FREE_LLM=false
RAPID_OCR_ENABLED=false
```

### Database and Storage

```dotenv
DATABASE_URL=sqlite+aiosqlite:///./applyer.db
LANGGRAPH_CHECKPOINT_DB=checkpoints.db
RESUME_UPLOAD_DIR=./data/resumes
MAX_RESUME_SIZE_MB=5
```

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

### 4. Review or Resolve the Workflow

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

### 5. View History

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
| Start text workflow | POST | `/apply/text` | Bearer |
| Start image workflow | POST | `/apply/image` | Bearer |
| Get application status | GET | `/apply/{thread_id}` | Bearer |
| Approve, edit, or reject | POST | `/apply/{thread_id}/approve` | Bearer |
| Get application history | GET | `/apply` | Bearer |
| Basic health | GET | `/health` | No |
| Detailed health | GET | `/health/detailed` | No |

## LLM Modes

### Standard Mode

Set:

```dotenv
FREE_LLM=false
```

The workflow uses the extractor, matcher, generator, corrector, and evaluator agents. It may run multiple correction iterations before approval.

### Free/Low-Usage Mode

Set:

```dotenv
FREE_LLM=true
LLM_PROVIDER=groq
GROQ_API_KEY=gsk-...
```

Free mode combines extraction and profile matching/draft generation into a reduced-call workflow. Code-level draft checks replace the normal correction/evaluation loop, and identical requests are cached by user, input, and profile version. Results still require manual review when approval is enabled.

### Local RapidOCR Mode

Set:

```dotenv
RAPID_OCR_ENABLED=true
```

Uploaded screenshots are processed locally with RapidOCR before the text extraction workflow. The image is not sent to a vision model in this mode.

## Safety and Email Sending

Keep these defaults until the complete workflow has been tested:

```dotenv
DRY_RUN=true
AUTO_SEND=false
```

- **Dry run**: The system prepares and logs email delivery but does not send it.
- **Human approval**: `AUTO_SEND=false` keeps the LangGraph workflow paused for review.
- **Rate limit**: Live sends are limited by `MAX_EMAILS_PER_DAY`.
- **Duplicate detection**: Repeated applications to the same company, role, and recipient are flagged.
- **Email validation**: Recipient syntax and optional MX checks are performed.
- **Fact grounding**: Profile data is used to reduce unsupported claims in generated emails.

Before enabling live sending:

1. Test signup, resume parsing, extraction, and review in the UI.
2. Verify the generated recipient, subject, body, and resume attachment.
3. Set `DRY_RUN=false`.
4. Keep `AUTO_SEND=false`.
5. Approve every email deliberately.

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

### SMTP authentication failed

- Verify 2-Step Verification is enabled
- Use a Google App Password, not the normal account password
- Confirm `SMTP_USERNAME`, `FROM_EMAIL`, and `SMTP_APP_PASSWORD`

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
