#!/usr/bin/env bash
# Docker entrypoint — run migrations then start the server.

set -e

bash scripts/prestart.sh

exec fastapi dev main.py --host 0.0.0.0 --port 8000
