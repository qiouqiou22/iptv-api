#!/bin/sh
set -eu
cd "$(dirname "$0")"
exec python3.13 run_home.py "$@"
