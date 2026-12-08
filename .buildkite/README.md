# Buildkite CI Configuration

This directory contains the Buildkite pipeline configuration for the Pulumi repository.

## Pipeline Structure

### `pipeline.yml`
The main pipeline configuration with:
- **6 parallel builds** for different platforms (linux/darwin/windows × amd64/arm64)
- **4 parallel unit test shards** for `pkg/`
- **2 parallel SDK test shards** for `sdk/`
- **4 parallel integration test shards** for `tests/`
- **Codegen tests** (sequential)
- **Acceptance tests** (2 parallel shards)

### `dynamic-pipeline.py`
A Python script that generates a minimal pipeline based on changed files. This can significantly reduce CI time by only running affected tests.

Usage:
```bash
.buildkite/dynamic-pipeline.py > .buildkite/pipeline-generated.yml
```

## Expected Time Improvements

| Component | GitHub Actions | Buildkite | Savings |
|-----------|---------------|-----------|---------|
| Setup/Matrix | 3-5m | 1m | -4m |
| Build (6 platforms) | 12m | 8m | -4m |
| Unit Tests | 15m | 8m | -7m |
| Integration Tests | 20m | 12m | -8m |
| **Total** | **~39m** | **~25m** | **-14m** |

With dynamic pipelines and test analytics: **~12-15m**

## Agent Requirements

The pipeline requires agents with:
- Go 1.21+
- Node.js 20.x
- Python 3.9+
- .NET 8.x
- Java 11
- protoc
- Standard Unix tools (make, git, etc.)

## Setting Up Buildkite

1. Create a Buildkite organization
2. Create a new pipeline pointing to this repo
3. Install the Buildkite agent on your CI machines
4. Configure the agent token in the pipeline settings

## Test Analytics

Enable Buildkite Test Analytics for:
- Automatic test sharding by duration
- Flaky test detection
- Test history and trends

Add to pipeline steps:
```yaml
plugins:
  - buildkite/test-analytics#v1: {}
```

## Dynamic Pipelines

For PRs with limited changes, use the dynamic pipeline:
```yaml
steps:
  - label: "Generate Pipeline"
    command: .buildkite/dynamic-pipeline.py
    plugins:
      - buildkite/pipeline-upload#v1: {}
```

This analyzes changed files and only runs affected tests, reducing CI time from 39m to ~10m for small PRs.
