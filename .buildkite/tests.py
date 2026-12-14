# Copyright 2026, Pulumi Corporation.
"""Expand the default on-pr.yml matrix into native Buildkite jobs."""

import itertools
import json
import subprocess

CLI = {
    "integration-test": ("integration", "linux-amd64-integration.tar.gz"),
    "lowest-python-deps-test": ("integration", "linux-amd64-integration.tar.gz"),
    "performance-test": ("release", "linux-amd64-release.tar.gz"),
}


def jobs(kind, versions, modules=(), packages=()):
    args = [
        "scripts/get-job-matrix.py",
        "generate-matrix",
        "--kind",
        kind,
        "--codegen-tests",
        "--platform",
        "ubuntu-latest",
        "--version-set",
        *versions,
    ]
    for path, count in modules:
        args.extend(["--partition-module", path, str(count)])
    for package, path, count in packages:
        args.extend(["--partition-package", f"github.com/pulumi/pulumi/{package}", path, str(count)])
    matrix = json.loads(subprocess.check_output(args))
    for version, suite in itertools.product(matrix["version-set"], matrix["test-suite"]):
        yield step(kind, version, suite)


def step(kind, version, suite):
    tools = " ".join(
        f"{tool}@{version[key].removesuffix('.x')}"
        for tool, key in (("go", "go"), ("node", "nodejs"), ("python", "python"), ("dotnet", "dotnet"))
    )
    job = {
        "label": f"{kind}: {suite['name']} on linux/{version['name']}",
        "agents": {"queue": "hosted"},
        "image": "ghcr.io/mcncl/pulumi-ci:latest",
        "command": f"mise trust && mise exec {tools} maven@3.9.16 bun@1.4.3 -- bash .buildkite/test.sh",
        "timeout_in_minutes": 70,
        "artifact_paths": ["coverage/*", "junit/*.xml", "test-results/*.json"],
        "env": {
            "TEST_COMMAND": suite["command"],
            "TEST_KIND": kind,
            "VERSION_SET": version["name"],
            "MISE_LOCKFILE": "false",
        },
    }
    if kind in CLI:
        producer, job["env"]["CLI_ARCHIVE"] = CLI[kind]
        job["depends_on"] = [producer, "sdks"]
    return job


def tests():
    # Keep partition counts and package paths aligned with ci.yml.
    yield from jobs(
        "unit-test",
        ["current"],
        [
            ("pkg", 7),
            ("sdk", 1),
            ("sdk/go/pulumi-language-go", 1),
            ("tests", 8),
            (".golangci/plugins/noosexit", 1),
            (".golangci/plugins/requiredfield", 1),
            (".golangci/plugins/testifymsg", 1),
        ],
        [("pkg/v3/testing/pulumi-test-language", "pkg/testing/pulumi-test-language", 2)],
    )
    yield from jobs(
        "integration-test",
        ["current"],
        [("pkg", 1), ("sdk", 1), ("tests", 4)],
        [
            ("sdk/go/pulumi-language-go/v3", "sdk/go/pulumi-language-go", 3),
            ("sdk/pcl/v3/cmd/pulumi-language-pcl", "sdk/pcl/cmd/pulumi-language-pcl", 2),
            ("sdk/nodejs/cmd/pulumi-language-nodejs/v3", "sdk/nodejs/cmd/pulumi-language-nodejs", 3),
            ("sdk/python/cmd/pulumi-language-python/v3", "sdk/python/cmd/pulumi-language-python", 4),
            ("tests/stack", "tests/stack", 2),
            ("tests/smoke", "tests/smoke", 4),
            ("tests/integration", "tests/integration", 8),
        ],
    )
    yield from jobs("lowest-python-deps-test", ["minimum"])
    yield from jobs("performance-test", ["minimum", "current"])
    version = json.loads(
        subprocess.check_output(
            ["scripts/get-job-matrix.py", "generate-version-set", "--version-set", "current"]
        )
    )
    yield step("fuzz-test", version, {"name": "Lifecycle", "command": "make test_lifecycle_fuzz"})


if __name__ == "__main__":
    print(json.dumps({"steps": list(tests())}))
