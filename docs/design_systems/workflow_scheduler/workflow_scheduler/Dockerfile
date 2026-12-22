
FROM python:3.11-slim

WORKDIR /app

# Install Poetry
RUN pip install --no-cache-dir "poetry>=2,<3"

# Install project dependencies
COPY pyproject.toml poetry.lock ./
RUN poetry config virtualenvs.create false \
    && poetry install --no-root --with dev --no-interaction

# Copy source code and tests
COPY src/ ./src/
COPY tests/ ./tests/

# Install the project itself
RUN poetry install --with dev --no-interaction

# Default command (overridden by Docker Compose for tests)
CMD ["uvicorn", "event_scheduler.api:app", "--host", "0.0.0.0", "--port", "8000"]
