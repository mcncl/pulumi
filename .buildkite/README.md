# Pulumi PR checks on Buildkite

The pipeline targets the default code-change workflow in `.github/workflows/on-pr.yml`.
The optional `ci/test` label adds macOS tests and more language versions on GitHub Actions. This pipeline does not include that extension.

## Agent requirements

All jobs use the `hosted` Linux AMD64 queue and the image from `Dockerfile.linux`.
Linux builds all six CLI targets and the display WASM module.
The test jobs install the C compiler for race detection if necessary.

Linux runs the unit and integration suites, including the packages in the Windows acceptance matrix.
Separate jobs cross-compile Windows AMD64 Go tests and run the packaged Windows CLI under Wine.
The CLI check creates a local stack, verifies a configuration value, and removes the stack.
These jobs do not reproduce native Windows unit and acceptance coverage. The Windows ARM64 build is compile-only.

Use trusted commits for runs with cloud access. Supply the test account, organization, and credentials through the CI environment.
Use `PULUMI_TEST_OWNER`, `PULUMI_TEST_ORG`, and the test environment variables in `.github/workflows/ci-run-test.yml`.
`GOOGLE_APPLICATION_CREDENTIALS` must point to a file on the agent. Never put credentials in the pipeline or upload them as artifacts.

## How the checks run

`matrix.sh` installs the same gotestsum revision as `ci.yml`. `tests.py` uses `scripts/get-job-matrix.py` for package selection and test partitions.
Keep the partition arguments in sync with `ci.yml`. The upload disables interpolation to preserve test filters.

Unit tests and fuzz tests can run independently of the CLI builds. Other tests download the matching CLI archive from the same build.
Performance tests use release binaries without race detection or coverage. Each test agent builds and links the Node SDK before it runs tests.
Buildkite stores test results and coverage files as artifacts. The pipeline does not publish to Codecov.

To inspect the generated jobs without uploading them, run this command on a Linux agent with the project tools:

```sh
env BUILDKITE_PIPELINE_UPLOAD_DRY_RUN=true bash .buildkite/matrix.sh
```
