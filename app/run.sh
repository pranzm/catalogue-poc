#!/usr/bin/env bash
set -euo pipefail
export APP_PORT=${APP_PORT:-8000}
uvicorn app.main:app --reload --port "$APP_PORT"
export CATALOGUE_FALLBACK_FONT="/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
