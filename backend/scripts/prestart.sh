#!/usr/bin/env bash
# Runs before the app starts — migrations + optional seed data.
# Used by both start.sh (production) and tests-start.sh (testing).

set -e
set -x

# Ensure src package is importable from standalone scripts
export PYTHONPATH="/app:${PYTHONPATH:-}"

# Wait for DB to be ready
python scripts/wait_for_db.py

# Run all pending migrations
alembic upgrade head

# Seed initial data (admin user, etc.) — idempotent
python scripts/seed.py
