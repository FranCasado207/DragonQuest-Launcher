#!/bin/sh
# Starts the launcher. Needs Python 3.10+ and PySide6 (see README.md).
cd "$(dirname "$(readlink -f "$0")")" && exec python3 -m dqlauncher
