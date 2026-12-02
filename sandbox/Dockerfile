# DataPilot analysis sandbox image.
#
# Separate from the FastAPI backend image. Contains only the pinned runtime
# dependencies required for the MVP (Python, pandas, duckdb, numpy).
# Generated analysis code executes here inside a restricted Docker container
# created and controlled by the trusted sandbox manager (Prompt 21).
#
# Build:
#   docker build -t datapilot-sandbox:latest -f sandbox/Dockerfile sandbox/
#
# The container runs generated code as a non-root user with a read-only root
# filesystem, read-only input mount, bounded output, no network, and all
# Linux capabilities dropped. The trusted sandbox manager enforces these
# settings in application code; never from model output.

FROM python:3.12-slim

# Pinned runtime dependencies only. No package installation at runtime.
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
    && rm -rf /tmp/requirements.txt /root/.cache/pip

# Fixed paths for the sandbox contract.
# /input is mounted read-only by the trusted sandbox manager with the job's
# dataset CSV at /input/data.csv.
# /output is a bounded writable directory for the result artifact.
RUN mkdir -p /input /output

# Non-root execution user. All generated code runs as this user.
RUN groupadd -r datapilot && useradd -r -g datapilot -d /home/datapilot datapilot
WORKDIR /home/datapilot

# Copy the runner into the image (trusted code, not generated code).
COPY runner.py /home/datapilot/runner.py
RUN chown datapilot:datapilot /home/datapilot/runner.py

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

USER datapilot

ENTRYPOINT ["python", "/home/datapilot/runner.py"]
