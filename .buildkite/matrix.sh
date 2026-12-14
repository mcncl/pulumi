#!/usr/bin/env bash
# Copyright 2026, Pulumi Corporation.
set -euo pipefail

# Pulumi uses this fork for test-level partitions, not the released test runner.
tools=$(mktemp -d)
curl -fsSL --retry 3 https://codeload.github.com/dnephin/gotestsum/tar.gz/d09768c81065b404caed0855eb3ab8f11a2a4431 |
    tar xz --strip-components=1 -C "$tools"
go -C "$tools" build -o "$tools/gotestsum" .
export PATH="$tools:$PATH"
mkdir -p test-results
python3 .buildkite/tests.py > "$tools/steps.json"
buildkite-agent pipeline upload --no-interpolation "$tools/steps.json"
