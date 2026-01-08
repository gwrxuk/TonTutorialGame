# =============================================================================
# TON Tutorial Generator - Docker Image
# Multi-stage build for optimized production image
# =============================================================================

FROM python:3.12-slim as builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir /build/wheels -r requirements.txt

# =============================================================================
# Production image
# =============================================================================

FROM python:3.12-slim

LABEL maintainer="TON Documentation Team"
LABEL description="Interactive tutorial generator for TON developers"
LABEL version="1.0.0"

# Create non-root user
RUN groupadd -r tongen && useradd -r -g tongen tongen

WORKDIR /app

# Install runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy wheels and install
COPY --from=builder /build/wheels /wheels
COPY requirements.txt .
RUN pip install --no-cache-dir /wheels/* \
    && rm -rf /wheels

# Copy protobuf files and compile
COPY proto/ /app/proto/
RUN python -m grpc_tools.protoc \
    -I/app/proto \
    --python_out=/app \
    --grpc_python_out=/app \
    /app/proto/tutorial.proto

# Copy application code
COPY app/ /app/

# Create directories
RUN mkdir -p /app/input /app/output /app/templates \
    && chown -R tongen:tongen /app

# Copy templates
COPY app/templates/ /app/templates/

# Environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PLAN_PATH=/app/input/tonplan.txt
ENV OUTPUT_DIR=/app/output
ENV GRPC_PORT=50051

# Expose ports
EXPOSE 8000
EXPOSE 50051

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Switch to non-root user
USER tongen

# Default command - run both FastAPI and gRPC
CMD ["python", "-m", "uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]

