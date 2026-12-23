#!/bin/sh
set -eu
cd "$(dirname "$0")"
case "${1:-check}" in
  check) exec "${PYTHON:-python3}" -m unittest discover -s tests -v ;;
  quick) exec "${PYTHON:-python3}" -m phenotype infer human ;;
  *) printf '%s\n' 'usage: sh run.sh [check|quick]' >&2; exit 2 ;;
esac
