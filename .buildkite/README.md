# Buildkite CI Configuration

## Overview

This directory contains the Buildkite pipeline configuration for migrating Pulumi's CI from GitHub Actions.

**Target:** Reduce CI time from ~39 minutes (GitHub Actions) to ~20 minutes (Buildkite).

## Pipeline Structure

### Queue Routing

| Job Type | Queue | Agent |
|----------|-------|-------|
| Linux builds/tests | `linux` | Hosted Linux AMD64 (4 CPU, 16GB) |
| macOS builds/tests | `mac` | Hosted macOS ARM64 M4 (6 CPU, 28GB) |
| Windows builds | `linux` | Cross-compiled from Linux |

### Stages

All builds and lint start in parallel (no setup step needed):

1. **Build** (parallel) - 6 platform builds
2. **Lint** - Go linting (runs alongside builds)
3. **Unit Tests** (4 shards) - `pkg/` tests
4. **SDK Tests** (2 shards) - `sdk/` tests
5. **Integration Tests** (4 shards) - `tests/` tests
6. **Codegen Tests** - Code generation tests
7. **Acceptance Tests** (2 shards) - End-to-end tests

## Custom Agent Image

The `linux` queue uses a custom Docker image built from `Dockerfile.linux`.

### Build and Push

```bash
cd /Users/ben/code/github.com/mcncl/pulumi

# Build the image
docker build -f .buildkite/Dockerfile.linux -t pulumi-ci:latest .

# Tag for GHCR
docker tag pulumi-ci:latest ghcr.io/mcncl/pulumi-ci:latest

# Login to GHCR
gh auth token | docker login ghcr.io -u mcncl --password-stdin

# Push to GHCR
docker push ghcr.io/mcncl/pulumi-ci:latest
```

### Configure the Queue

1. Go to Buildkite UI → Organization → Clusters → Default cluster → Queues → linux
2. Under "Hosted Agent Configuration" → "Agent image reference"
3. Enter: `ghcr.io/mcncl/pulumi-ci:latest`
4. Save

### Included Dependencies (via mise)

All tools are managed by mise from `.mise.toml`:
- Go 1.27
- Node.js 22
- Python 3.11
- uv 0.13.1
- golangci-lint 2.14.0
- protoc 29.5
- .NET SDK 8.0
- OpenJDK 11
- Bun 1.3.14
- yarn, pnpm

## Expected Performance

| Component | GitHub Actions | Buildkite | Savings |
|-----------|---------------|-----------|---------|
| Build (6 platforms) | 12m | 8m | -4m |
| Unit Tests | 15m | 6m | -9m |
| Integration Tests | 20m | 10m | -10m |
| **Total** | **~39m** | **~18m** | **-21m** |

## Troubleshooting

### Missing `uv` or `golangci-lint`
Ensure the custom image is pushed and the `linux` queue is configured to use it.

### Windows Build Fails
Windows is cross-compiled from Linux. Go handles this natively with `GOOS=windows GOARCH=amd64`.

## Files

- `pipeline.yml` - Main Buildkite pipeline
- `Dockerfile.linux` - Custom agent image for Linux queue (uses mise)
- `dynamic-pipeline.py` - Smart pipeline generator (optional)
