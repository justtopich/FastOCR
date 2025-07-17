# FastOCR

OCR (Optical Character Recognition) service with async API using FastAPI and distributed processing.

## Stack

* [**FastAPI**](https://fastapi.tiangolo.com) for the Python backend API.
* [**Pydantic v2**](https://docs.pydantic.dev), Python validation library.
* [**PostgreSQL**](https://www.postgresql.org) as the SQL database.
* [**SQLAlchemy v2**](https://docs.sqlalchemy.org/en/20/changelog/whatsnew_20.html): Python SQL ORM toolkit.
* [**RabbitMQ**](https://www.rabbitmq.com/): message broker to communicate with workers.
* [**Pytest**](https://pytest.org) simple but effective tests.
* [**Poetry**](https://python-poetry.org/) Python packaging and dependency management made easy.
* [**Docker Compose**](https://www.docker.com) for create and running multi-container applications on Docker.
* [**pre-commit**](https://pre-commit.com/) manager for git pre-commit hooks:
  * black
  * mypy
  * flake8
  * isort




# Setup

Install project.
```shell
 poetry install --with dev
```



Start by poetry

```shell
poetry run start
```

by python directly
```shell
poetry run python -m app.main
```

by uvicorn with extra args

```shell
poetry run uvicorn app.main:app --host 0.0.0.0 --port 8080 --workers 2
```
