#!/usr/bin/env bash
# Run migrations then execute the test suite.
# Usage: bash scripts/tests-start.sh [pytest args...]
#   e.g. bash scripts/tests-start.sh -x --tb=short

set -e
set -x

bash scripts/prestart.sh

pytest "$@"
