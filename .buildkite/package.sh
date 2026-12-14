#!/usr/bin/env bash
# Copyright 2026, Pulumi Corporation.
set -euo pipefail

os=${1%-*}
arch=${1#*-}
export PULUMI_BUILD_MODE=normal PULUMI_ENABLE_RACE_DETECTION=false SIGN_WINDOWS_BINARIES=false
if [[ $2 == integration ]]; then
    if [[ $os == linux ]]; then export PULUMI_BUILD_MODE=coverage; fi
    if [[ $1 == linux-amd64 ]]; then bash .buildkite/compiler.sh; fi
    if [[ $os == darwin || $1 == linux-amd64 ]]; then export PULUMI_ENABLE_RACE_DETECTION=true; fi
fi

PULUMI_VERSION="$(.github/scripts/get-version)-alpha.${BUILDKITE_BUILD_NUMBER}"
export PULUMI_VERSION GORELEASER_CURRENT_TAG="v$PULUMI_VERSION"
# Resolve Go before the provider download switches to a directory outside the checkout.
mise trust
mise exec -- env GOOS="$os" GOARCH="$arch" ./scripts/prep-for-goreleaser.sh local
go run github.com/t0yv0/goreleaser-filter@v0.3.0 -goos "$os" -goarch "$arch" < .goreleaser.yml |
    mise exec goreleaser@2.18.0 -- goreleaser release -f - -p 5 --skip=validate --clean --snapshot

if [[ $os != js ]]; then
    suffix=tar.gz
    if [[ $os == windows ]]; then suffix=zip; fi
    mv goreleaser/*."$suffix" "$1-$2.$suffix"
    buildkite-agent artifact upload "$1-$2.$suffix"
fi
