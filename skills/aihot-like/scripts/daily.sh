#!/usr/bin/env bash
set -euo pipefail
python -m xinyuan_scan scan
python -m xinyuan_scan daily --days "${1:-3}" --limit "${2:-20}" --print

