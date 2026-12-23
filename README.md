# FastOCR

OCR (Optical Character Recognition) service with async API using FastAPI and distributed processing.

## Stack

* [**FastAPI**](https://fastapi.tiangolo.com) for the Python backend API.
* [**Pydantic v2**](https://docs.pydantic.dev), Python validation library.
* [**PostgreSQL**](https://www.postgresql.org) as the SQL database.
* [**SQLAlchemy v2**](https://docs.sqlalchemy.org/en/20/changelog/whatsnew_20.html): Python SQL ORM toolkit.
* [**RabbitMQ**](https://www.rabbitmq.com/): message broker to communicate with workers.
* **[EasyOCR](https://github.com/JaidedAI/EasyOCR)**: Ready-to-use OCR with 80+ supported languages and all popular writing scripts including: Latin, Chinese, Arabic, Devanagari, Cyrillic, etc.
* [**Pytest**](https://pytest.org) simple but effective tests.
* [**Poetry**](https://python-poetry.org/) Python packaging and dependency management made easy.
* [**OAuth2**](https://oauth.net/2). Industry-standard protocol for authorization.
* [**Docker Compose**](https://www.docker.com) for create and running multi-container applications on Docker.
* [**pre-commit**](https://pre-commit.com/) manager for git pre-commit hooks:
  * black
  * mypy
  * flake8
  * isort
  * gitleaks


# Setup

## Requirements:

- PostgreSQL
- RabbitMQ (or use `docker-compose_rabbitmq.yml`)

## Installation

1. Start PostgreSQL and RabbitMQ.

2. Create PostgreSQL user:

```sql
CREATE USER fastocr WITH PASSWORD 'fastocr';
GRANT CREATE ON DATABASE postgres TO fastocr;
```

3. Configure credentials and connections in `.env` file.

4. Install project:

```shell
poetry install
```

Start by poetry:

```shell
poetry run start
```

or by python directly:
```shell
poetry run python -m app.main
```

or by uvicorn with extra args:

```shell
poetry run uvicorn app.main:app --host 0.0.0.0 --port 8080 --workers 2
```

First start will create database.

5. Crete admin user:

```shell
server/src/tools/create_user.py -u user -p 'pass' -su
```



## Using docker-compose

```shell
docker-compose up
```

with rabbitMQ
```shell
docker-compose -f docker-compose_rabbitmq.yml up
```



# Development

## Tests

Run tests

```sh
poetry run pytest
```

## Hooks

Git hooks will run on every commit. To run manually execute

```sh
git add *
poetry run pre-commit run --all-files
```

## Migration

To make migration run

```shell
poetry run alembic upgrade head
```

Add changes

```shell
poetry run alembic revision --autogenerate -m "comment"
```
