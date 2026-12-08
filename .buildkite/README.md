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

1. **Setup** - Environment verification
2. **Build** (parallel) - 6 platform builds
   - linux/amd64, linux/arm64
   - darwin/amd64, darwin/arm64
   - windows/amd64 (cross-compile)
3. **Lint** - Go linting
4. **Unit Tests** (4 shards) - `pkg/` tests
5. **SDK Tests** (2 shards) - `sdk/` tests
6. **Integration Tests** (4 shards) - `tests/` tests
7. **Codegen Tests** - Code generation tests
8. **Acceptance Tests** (2 shards) - End-to-end tests

## Custom Docker Image

The `linux` queue uses a custom Docker image with all required dependencies:

```bash
# Build the image
docker build -f .buildkite/Dockerfile.linux -t pulumi-ci:latest .

# Push to your registry
docker tag pulumi-ci:latest <registry>/pulumi-ci:latest
docker push <registry>/pulumi-ci:latest
```

### Included Dependencies

- Go 1.23.4
- Node.js 20.x
- Python 3.x + uv
- golangci-lint v2.1.2
- protoc + generators
- .NET SDK 8.0
- OpenJDK 11
- Bun, yarn, pnpm

## Configuration

### Update Custom Image

In Buildkite UI:
1. Go to Organization → Clusters → Default cluster → Queues → linux
2. Set "Agent image reference" to your custom image

### Environment Variables

Set these in Buildkite pipeline settings:
- `PULUMI_ACCESS_TOKEN` - For Pulumi Cloud auth
- `CODECOV_TOKEN` - For coverage uploads (optional)

## Expected Performance

| Component | GitHub Actions | Buildkite | Savings |
|-----------|---------------|-----------|---------|
| Setup | 3-5m | 1m | -4m |
| Build (6 platforms) | 12m | 8m | -4m |
| Unit Tests | 15m | 6m | -9m |
| Integration Tests | 20m | 10m | -10m |
| **Total** | **~39m** | **~18m** | **-21m** |

## Troubleshooting

### Missing `uv`
Ensure the custom Docker image is configured for the `linux` queue.

### Missing `golangci-lint`
Same as above - the custom image includes this.

### Windows Build Fails
Windows is cross-compiled from Linux. If it fails, check that Go's Windows toolchain is available.
