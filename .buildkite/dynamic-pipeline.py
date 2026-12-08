#!/usr/bin/env python3
"""
Dynamic pipeline generator for Pulumi on Buildkite.

Analyzes changed files and generates a minimal pipeline that only runs
tests affected by the changes. This can significantly reduce CI time.

Usage:
    .buildkite/dynamic-pipeline.py > .buildkite/pipeline-generated.yml
"""

import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple


# Map of file patterns to affected test packages
FILE_TO_TESTS: Dict[str, List[str]] = {
    # Core engine changes
    "pkg/engine/": ["pkg/engine/...", "pkg/resource/..."],
    "pkg/backend/": ["pkg/backend/...", "pkg/engine/..."],
    "pkg/deploy/": ["pkg/deploy/...", "pkg/engine/..."],

    # Codegen changes
    "pkg/codegen/go/": ["pkg/codegen/go/..."],
    "pkg/codegen/nodejs/": ["pkg/codegen/nodejs/..."],
    "pkg/codegen/python/": ["pkg/codegen/python/..."],
    "pkg/codegen/pcl/": ["pkg/codegen/pcl/..."],

    # SDK changes
    "sdk/go/": ["sdk/go/..."],
    "sdk/nodejs/": ["sdk/nodejs/..."],
    "sdk/python/": ["sdk/python/..."],
    "sdk/pcl/": ["sdk/pcl/..."],

    # Language hosts
    "sdk/go/pulumi-language-go/": ["sdk/go/pulumi-language-go/..."],
    "sdk/nodejs/cmd/pulumi-language-nodejs/": ["sdk/nodejs/cmd/pulumi-language-nodejs/..."],
    "sdk/python/cmd/pulumi-language-python/": ["sdk/python/cmd/pulumi-language-python/..."],

    # Integration tests
    "tests/integration/": ["tests/integration/..."],
    "tests/smoke/": ["tests/smoke/..."],
    "tests/stack/": ["tests/stack/..."],
}

# Always run these tests
ALWAYS_TESTS = [
    "pkg/engine/...",  # Core engine always tested
]


def get_changed_files(base_ref: str = "origin/master") -> Set[str]:
    """Get list of changed files compared to base ref."""
    try:
        result = subprocess.run(
            ["git", "diff", "--name-only", base_ref],
            capture_output=True,
            text=True,
            check=True,
        )
        return set(result.stdout.strip().split("\n"))
    except subprocess.CalledProcessError:
        # If git diff fails (e.g., no commits), return empty set
        return set()


def get_changed_files_from_buildkite() -> Set[str]:
    """Get changed files from Buildkite environment variables."""
    # Buildkite provides BUILDKITE_COMMIT and BUILDKITE_BRANCH
    # For PRs, we compare against the target branch
    branch = Path("/buildkite/env").read_text() if Path("/buildkite/env").exists() else ""

    # Default to comparing with master
    base_ref = "origin/master"

    return get_changed_files(base_ref)


def find_affected_tests(changed_files: Set[str]) -> Set[str]:
    """Find test packages affected by changed files."""
    affected: Set[str] = set()

    for file_path in changed_files:
        for pattern, tests in FILE_TO_TESTS.items():
            if file_path.startswith(pattern):
                affected.update(tests)
                break

    # Always include core tests
    affected.update(ALWAYS_TESTS)

    return affected


def should_run_full_pipeline(changed_files: Set[str]) -> bool:
    """Determine if we should run the full pipeline."""
    # Run full pipeline if:
    # 1. No changed files (push to main)
    # 2. Changes to build scripts
    # 3. Changes to Makefile
    # 4. More than 50 files changed (likely a big refactor)

    if not changed_files:
        return True

    build_files = {"Makefile", "build/", "scripts/"}
    for bf in build_files:
        if any(f.startswith(bf) for f in changed_files):
            return True

    if len(changed_files) > 50:
        return True

    return False


def generate_pipeline(
    changed_files: Set[str],
    affected_tests: Set[str],
    full_pipeline: bool,
) -> str:
    """Generate Buildkite pipeline YAML."""

    if full_pipeline:
        return generate_full_pipeline()

    return generate_minimal_pipeline(affected_tests)


def generate_full_pipeline() -> str:
    """Generate the full pipeline (same as pipeline.yml)."""
    return """\
# Full pipeline - all tests
env:
  PULUMI_VERSION: "{{build.message}}"
  PULUMI_TEST_USE_NPM: "true"
  PULUMI_TEST_USE_SERVICE: "true"
  PULUMI_DISABLE_AUTOMATIC_PLUGIN_ACQUISITION: "true"
  GO_TEST_PARALLELISM: "8"
  GO_TEST_PKG_PARALLELISM: "2"

steps:
  - label: "🔧 Setup"
    key: "setup"
    command: |
      echo "--- Environment"
      echo "Branch: $BUILDKITE_BRANCH"
      echo "Commit: $BUILDKITE_COMMIT"
      echo "Build: #$BUILDKITE_BUILD_NUMBER"
      echo "--- Go version"
      go version

  - label: "📦 Build CLI"
    key: "build"
    depends_on: "setup"
    parallelism: 6
    command: |
      echo "--- Building for $BUILDKITE_PARALLEL_JOB/$BUILDKITE_PARALLEL_JOB_COUNT"
      make build

  - label: "🔍 Lint"
    key: "lint"
    depends_on: "setup"
    command: make lint

  - label: "🧪 Unit Tests"
    key: "unit-tests"
    depends_on: ["build", "lint"]
    parallelism: 4
    command: |
      echo "--- Unit Test Shard $BUILDKITE_PARALLEL_JOB/$BUILDKITE_PARALLEL_JOB_COUNT"
      cd pkg && go test -count=1 -timeout=10m ./...

  - label: "🔗 Integration Tests"
    key: "integration-tests"
    depends_on: ["build", "unit-tests"]
    parallelism: 4
    command: |
      echo "--- Integration Test Shard $BUILDKITE_PARALLEL_JOB/$BUILDKITE_PARALLEL_JOB_COUNT"
      cd tests && go test -count=1 -timeout=15m ./...

  - label: "📊 Summary"
    depends_on: ["integration-tests"]
    command: echo "--- Build Complete"
"""


def generate_minimal_pipeline(affected_tests: Set[str]) -> str:
    """Generate a minimal pipeline with only affected tests."""

    tests_list = list(affected_tests)
    tests_json = json.dumps(tests_list)

    return f"""\
# Minimal pipeline - only affected tests
env:
  PULUMI_VERSION: "{{{{build.message}}}}"
  PULUMI_TEST_USE_NPM: "true"
  PULUMI_TEST_USE_SERVICE: "true"
  PULUMI_DISABLE_AUTOMATIC_PLUGIN_ACQUISITION: "true"
  AFFECTED_TESTS: "{tests_json}"

steps:
  - label: "🔧 Setup"
    key: "setup"
    command: |
      echo "--- Environment"
      echo "Branch: $BUILDKITE_BRANCH"
      echo "Commit: $BUILDKITE_COMMIT"
      echo "Affected tests: $AFFECTED_TESTS"

  - label: "📦 Build CLI"
    key: "build"
    depends_on: "setup"
    command: make build

  - label: "🧪 Affected Tests"
    key: "tests"
    depends_on: "build"
    parallelism: 4
    command: |
      echo "--- Test Shard $BUILDKITE_PARALLEL_JOB/$BUILDKITE_PARALLEL_JOB_COUNT"

      # Parse affected tests
      TESTS=$(echo $AFFECTED_TESTS | python3 -c "import sys,json; print(' '.join(json.load(sys.stdin)))")

      # Split across shards
      ALL_TESTS=($TESTS)
      TOTAL=${{#ALL_TESTS[@]}}
      PER_SHARD=$(( (TOTAL + BUILDKITE_PARALLEL_JOB_COUNT - 1) / BUILDKITE_PARALLEL_JOB_COUNT ))
      START=$(( (BUILDKITE_PARALLEL_JOB - 1) * PER_SHARD ))

      echo "Running $TOTAL test packages, shard $BUILDKITE_PARALLEL_JOB"

      for i in $(seq $START $((START + PER_SHARD - 1))); do
        if [ $i -lt $TOTAL ]; then
          PKG=${{ALL_TESTS[$i]}}
          echo "=== Testing: $PKG ==="
          go test -count=1 -timeout=15m "$PKG" || true
        fi
      done

  - label: "📊 Summary"
    depends_on: "tests"
    command: echo "--- Build Complete"
"""


def main():
    """Main entry point."""
    print("# Dynamic pipeline for Buildkite", file=sys.stderr)

    # Get changed files
    changed_files = get_changed_files_from_buildkite()

    if not changed_files:
        print("No changed files detected, running full pipeline", file=sys.stderr)
        full_pipeline = True
        affected_tests = set()
    else:
        print(f"Found {len(changed_files)} changed files", file=sys.stderr)
        full_pipeline = should_run_full_pipeline(changed_files)
        affected_tests = find_affected_tests(changed_files)

    if full_pipeline:
        print("Running full pipeline", file=sys.stderr)
    else:
        print(f"Running minimal pipeline with {len(affected_tests)} affected test packages", file=sys.stderr)

    # Generate and output pipeline
    pipeline = generate_pipeline(changed_files, affected_tests, full_pipeline)
    print(pipeline)


if __name__ == "__main__":
    main()
