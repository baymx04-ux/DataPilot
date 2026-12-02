# DataPilot Sandbox

Isolated execution environment for generated analysis code. Separate from the
FastAPI backend image. Generated code never runs in the API process.

## Contents

- `Dockerfile` — builds the sandbox image (`datapilot-sandbox:latest`).
- `requirements.txt` — pinned runtime dependencies (pandas, duckdb, numpy).
- `runner.py` — trusted runner: loads CSV into `df`, executes generated code,
  captures bounded output, writes a JSON result document.
- `.gitignore` — ignores build artifacts and output files.

## Build the sandbox image

```bash
# From the repository root
docker build -t datapilot-sandbox:latest -f sandbox/Dockerfile sandbox/
```

This installs only the pinned runtime dependencies at **build time**. No
package installation or download is permitted at runtime inside the container.

## Test the runner (without Docker)

The runner can be exercised locally with the backend virtual environment
(which has pandas, duckdb and numpy installed):

```bash
cd backend
source .venv/bin/activate

# Create a sample CSV
python -c "
import pandas as pd
pd.DataFrame({'city': ['NYC','LA','NYC'], 'revenue': [100.0, 200.0, 300.0]}).to_csv('/tmp/dp_test.csv', index=False)
"

# Run valid analysis code
python ../sandbox/runner.py \
  --code "result = df.groupby('city')['revenue'].sum().reset_index().to_dict('records')" \
  --input /tmp/dp_test.csv \
  --output /tmp/dp_result.json \
  --timeout 10

cat /tmp/dp_result.json | python3 -m json.tool
```

Expected output: a JSON document with `status: "ok"`, `exit_code: 0`, and the
aggregated result.

## Run inside Docker (full sandbox)

```bash
# Build the image
docker build -t datapilot-sandbox:latest -f sandbox/Dockerfile sandbox/

# Run a job (trusted sandbox manager enforces container restrictions;
# see IMPLEMENTATION_PLAN.md Section 10 and Prompt 21)
docker run --rm \
  --network none \
  --read-only \
  --tmpfs /output:rw,size=16m \
  --mount type=bind,src=/tmp/dp_test.csv,dst=/input/data.csv,readonly \
  --user datapilot \
  --memory=512m \
  --cpus=1.0 \
  --pids-limit=64 \
  --security-opt no-new-privileges \
  --cap-drop ALL \
  datapilot-sandbox:latest \
  --code "result = df.groupby('city')['revenue'].sum().reset_index().to_dict('records')" \
  --timeout 10

cat /output/result.json
```

## Security contract enforced by the container (Prompt 21)

The trusted sandbox manager (not this image) enforces:
- Network mode `none`
- Non-root user (`datapilot`)
- Read-only root filesystem
- Read-only input mount at `/input/data.csv`
- Bounded writable output at `/output`
- Memory, CPU and PID limits
- Wall-clock timeout
- Bounded stdout/stderr
- All Linux capabilities dropped
- `no-new-privileges`
- Seccomp profile
- No Docker socket, no host mounts other than input/output
- No environment secrets
- Automatic container removal

## Security testing (Prompt 22)

Actual sandbox security tests run generated code inside the container and
verify that it cannot access the network, read environment secrets, read
arbitrary host files, write to the mounted input, access the Docker socket,
spawn unlimited processes, or run beyond timeout. These tests require Docker.

## Residual risks

Container escape vulnerabilities, host kernel risk, Docker daemon trust,
denial of service, malicious data files, and dependency vulnerabilities
remain. For higher assurance, use a dedicated VM or stronger sandbox
technology in a later version. Docker provides defense-in-depth, not a
guarantee against container escape.
