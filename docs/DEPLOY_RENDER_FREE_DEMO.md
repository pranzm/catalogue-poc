# Deploy Demo on Render (Free Tier)

This project can be deployed as a **single Render Web Service** (Docker) so the React UI, FastAPI API, and `/data` assets all share one domain.

## Why This Setup

- No frontend/backend CORS issues in production
- No `/data` asset URL rewrite changes needed
- Easiest demo URL to share

## Files Added for This

- `Dockerfile` (builds `web/`, runs `app/`)
- `render.yaml` (Render Blueprint config)
- `.dockerignore` (keeps local DB/data/venv out of Docker build context)

## Before You Deploy

- Commit your changes to GitHub/GitLab/Bitbucket
- Make sure large local files are not tracked (`app/catalogue.db`, `app/data/`, `app/.venv/`)

## Deploy Steps (Render)

1. Create a Render account and connect your Git repository.
2. In Render, choose **New +** -> **Blueprint**.
3. Select this repository.
4. Render will detect `render.yaml` and propose the `catalogue-poc-demo` web service.
5. Deploy.

## Demo Notes / Limitations

- The app writes uploads, generated assets, and SQLite data to the service filesystem.
- On free demo infrastructure, treat storage as **ephemeral** (data may be lost after redeploy/restart).
- Good for demos, not for persistent production data.

## Optional Tuning

- `CATALOGUE_BG_DPI` is set to `120` in `render.yaml` to reduce memory/CPU load on free instances.
- Increase to `150` later if you need sharper backgrounds and the instance can handle it.
