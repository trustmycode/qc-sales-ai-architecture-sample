FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN useradd --create-home --uid 10001 sampleapp

COPY requirements.txt ./
RUN python -m pip install --upgrade pip==25.1.1 \
    && pip install --requirement requirements.txt

COPY app ./app
COPY alembic ./alembic
COPY alembic.ini pyproject.toml ./

USER sampleapp

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]

