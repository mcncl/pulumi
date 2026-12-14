#!/usr/bin/env bash
# Copyright 2026, Pulumi Corporation.
set -euo pipefail

# The Go race detector needs a C compiler on Linux.
if ! command -v gcc >/dev/null; then
    apt-get update -qq
    apt-get install --no-install-recommends -y gcc libc6-dev
fi
