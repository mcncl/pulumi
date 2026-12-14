#!/usr/bin/env bash
# Copyright 2026, Pulumi Corporation.
set -euo pipefail

PULUMI_VERSION="$(.github/scripts/get-version)-alpha.${BUILDKITE_BUILD_NUMBER}"
export PULUMI_VERSION
PYPI_VERSION=$(scripts/pulumi-version.sh python)
export PYPI_VERSION
sed -i "s/^version = .*/version = \"${PYPI_VERSION}\"/g" sdk/python/pyproject.toml
make -C sdk/python build_package
make -C sdk/nodejs build_package
(cd sdk/nodejs/bin && npm pack)
make -C npm test
(cd npm && npm pack)
