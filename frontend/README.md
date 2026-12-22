# AI Job Applier UI

Production React frontend for the FastAPI + LangGraph AI Job Applier backend.

## Stack

- React 18 and JavaScript JSX
- Vite and Tailwind CSS
- React Router
- TanStack Query
- React Hook Form and Zod
- Axios
- Vitest, Testing Library, and MSW

## Setup

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

The app runs at `http://localhost:3000`.

## Environment

- `VITE_API_BASE_URL`: backend origin. Default: `http://localhost:8000`
- `VITE_USE_MOCKS`: set to `true` to start MSW without a running backend

For CORS-free local development, use `/api` as `VITE_API_BASE_URL`. Vite proxies `/api` to `http://localhost:8000`.

Verify backend request and response schemas at:

- `http://localhost:8000/docs`
- `http://localhost:8000/openapi.json`

## Scripts

```bash
npm run dev
npm run build
npm run lint
npm run format
npm run test
npm run test:watch
```

## Mock mode

Set `VITE_USE_MOCKS=true` in `.env`, then run `npm run dev`. MSW provides health, profile, application, and history demo responses.

## Docker

```bash
cd frontend
docker build -t ai-job-applier-ui .
docker run --rm -p 3000:80 ai-job-applier-ui
```

The container serves the SPA and proxies `/api` to `host.docker.internal:8000`.

## Project structure

```text
src/
  api/
  components/
  hooks/
  lib/
  mocks/
  pages/
  test/
  types/
```
