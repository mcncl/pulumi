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

The `linux` queue uses a custom Docker image built by Buildkite.

### How to Configure

1. **Upload the Dockerfile** to the `linux` queue:
   - Go to Buildkite UI → Organization → Clusters → Default cluster → Queues → linux
   - Scroll to "Custom agent image"
   - Upload `.buildkite/Dockerfile.linux`
   - Click "Build image"

2. **Buildkite will:**
   - Build the image from the Dockerfile
   - Store it in Buildkite's registry
   - Use it for all jobs on the `linux` queue

3. **Update the image** anytime by uploading a new Dockerfile and rebuilding.

### Included Dependencies

- Go 1.23.4
- Node.js 20.x
- Python 3.x + uv
- golangci-lint v2.1.2
- protoc + generators
- .NET SDK 8.0
- OpenJDK 11
- Bun, yarn, pnpm

## Expected Performance

| Component | GitHub Actions | Buildkite | Savings |
|-----------|---------------|-----------|---------|
| Build (6 platforms) | 12m | 8m | -4m |
| Unit Tests | 15m | 6m | -9m |
| Integration Tests | 20m | 10m | -10m |
| **Total** | **~39m** | **~18m** | **-21m** |

## Troubleshooting

### Missing `uv` or `golangci-lint`
Ensure the custom Dockerfile has been uploaded and built in the `linux` queue settings.

### Windows Build Fails
Windows is cross-compiled from Linux. Go handles this natively with `GOOS=windows GOARCH=amd64`.

## Files

- `pipeline.yml` - Main Buildkite pipeline
- `Dockerfile.linux` - Custom agent image for Linux queue
- `dynamic-pipeline.py` - Smart pipeline generator (optional)
