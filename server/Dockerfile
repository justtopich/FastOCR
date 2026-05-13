FROM python:3.11.13-slim-bookworm AS builder
LABEL authors="Alex Whiteeyes <justtopich@gmail.com>"

RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*
RUN curl -sSL https://install.python-poetry.org | python -

ENV PYTHONUNBUFFERED=1 \
   PYTHONDONTWRITEBYTECODE=1 \
   POETRY_VIRTUALENVS_CREATE=false \
   POETRY_CACHE_DIR=/tmp/poetry_cache \
   PATH="/root/.local/bin:$PATH" \
   PYTHONPATH="/fastocr/src:PYTHONPATH"

WORKDIR "/fastocr"
COPY pyproject.toml poetry.lock README.md ./
COPY server/src/app /fastocr/src

RUN poetry check
RUN poetry install --no-interaction --without dev --no-cache && rm -rf $POETRY_CACHE_DIR

WORKDIR "/fastocr"

EXPOSE 1752
CMD ["poetry", "run", "start"]
