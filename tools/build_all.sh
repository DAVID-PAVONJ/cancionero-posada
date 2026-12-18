#!/usr/bin/env bash
# Atajo para GitHub Actions / Linux / Mac: misma lógica que tools/generar_todo.py
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/generar_todo.py
