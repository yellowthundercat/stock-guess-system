#!/bin/bash
# Daily run wrapper — invoked by launchd (com.dutrinh.stock-guess-daily)
# Logs each run with timestamp; exit code propagated to launchd.

set -uo pipefail

PROJECT_DIR="/Users/dutrinh/Documents/pet_project/stock-guess-system"
LOG_DIR="$HOME/Library/Logs"
LOG_FILE="$LOG_DIR/stock-guess-daily.log"

mkdir -p "$LOG_DIR"

cd "$PROJECT_DIR"

# Activate venv so `python` resolves to the project interpreter
source "$PROJECT_DIR/venv/bin/activate"

{
  echo ""
  echo "=================================================================="
  echo "  $(date '+%Y-%m-%d %H:%M:%S %Z') — make daily"
  echo "=================================================================="
  /usr/bin/make daily
  rc=$?
  echo "exit=$rc  $(date '+%Y-%m-%d %H:%M:%S %Z')"
  exit $rc
} >> "$LOG_FILE" 2>&1
