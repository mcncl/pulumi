#!/usr/bin/env bash
# Copyright 2026, Pulumi Corporation.
set -euo pipefail

bash .buildkite/compiler.sh
export GO_TEST_PARALLELISM=8 GO_TEST_PKG_PARALLELISM=2
# Match ci-run-test.yml for fork PRs. Pulumi's test helpers decide which tests need credentials.
export CI=true PULUMI_CI_SECRETS_UNAVAILABLE=true TEST_ALL_DEPS='' GO_TEST_SHUFFLE=off
export PULUMI_TEST_OWNER=moolumi PULUMI_TEST_ORG=moolumi
export PULUMI_TEST_USE_NPM=true PULUMI_TEST_USE_SERVICE=false PULUMI_DISABLE_AUTOMATIC_PLUGIN_ACQUISITION=true
export GIT_AUTHOR_NAME='Pulumi CI' GIT_AUTHOR_EMAIL='ci@example.com'
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
export PYTHON=python DOTNET_ROLL_FORWARD=Major DOTNET_CLI_TELEMETRY_OPTOUT=true
export PULUMI_HOME="$PWD/home" PULUMI_GO_DEP_ROOT="${PWD%/*}"
PULUMI_ROOT=$(mktemp -d)
export PULUMI_ROOT PULUMI_NODE_MODULES="$PULUMI_ROOT/node_modules"
PULUMI_VERSION="$(.github/scripts/get-version)-alpha.${BUILDKITE_BUILD_NUMBER}"
export PULUMI_VERSION

if [[ $TEST_KIND != performance-test && $TEST_KIND != fuzz-test ]]; then
    export PULUMI_TEST_COVERAGE_PATH="$PWD/coverage"
    PULUMI_GOCOVERDIR=$(mktemp -d)
    export PULUMI_GOCOVERDIR GOCOVERDIR="$PULUMI_GOCOVERDIR"
fi

if [[ -n ${CLI_ARCHIVE:-} ]]; then
    buildkite-agent artifact download "$CLI_ARCHIVE" .
    mkdir -p bin
    tar xzf "$CLI_ARCHIVE" -C bin --strip-components=1
    test -x bin/pulumi-language-dotnet
    export PATH="$PWD/bin:$PATH"
    ./bin/pulumi version
fi

go install gotest.tools/gotestsum@v1.13.0
gopath=$(go env GOPATH)
export PATH="$gopath/bin:$PATH"
gotestsum --version
# Use a prebuilt interpreter. The agent image lacks the tools to compile CPython.
uv venv --managed-python --seed --python "${UV_PYTHON:?}" "$PULUMI_ROOT/python"
export PATH="$PULUMI_ROOT/python/bin:$PATH"
python -m pip install --upgrade pip requests wheel urllib3 chardet build poetry
make -C sdk/nodejs build_package
(cd sdk/nodejs/bin && npm link && yarn link && bun link)
make -C sdk/python ensure
if [[ $VERSION_SET != current ]]; then export PULUMI_ACCEPT=TRUE; fi

if [[ $TEST_KIND == unit-test ]]; then
    # Let CI detection tests select their own provider and enforce file permissions even as root.
    env -u BUILDKITE setpriv --bounding-set=-dac_override,-dac_read_search bash -eo pipefail -c "${TEST_COMMAND:?}"
else
    bash -eo pipefail -c "${TEST_COMMAND:?}"
fi

if [[ -n ${PULUMI_GOCOVERDIR:-} ]] && compgen -G "$PULUMI_GOCOVERDIR/covmeta.*" >/dev/null; then
    go tool covdata textfmt -i="$PULUMI_GOCOVERDIR" -o="coverage/integration-$BUILDKITE_JOB_ID.cov"
fi
if [[ -d sdk/nodejs/.nyc_output ]]; then
    (cd sdk/nodejs && npx nyc report --reporter=cobertura --report-dir "$PWD/../../coverage")
fi
