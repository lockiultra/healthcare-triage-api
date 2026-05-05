.PHONY: help install dev lint typecheck test test-cov migrate revision up down fmt

help:
	@echo "install      install runtime + dev deps"
	@echo "dev          run uvicorn with reload"
	@echo "lint         ruff check"
	@echo "fmt          ruff format"
	@echo "typecheck    mypy"
	@echo "test         pytest"
	@echo "migrate      alembic upgrade head"
	@echo "revision     alembic revision -m '...' --autogenerate"
	@echo "up           docker compose up --build"
	@echo "down         docker compose down -v"

install:
	pip install -e .[dev]

dev:
	uvicorn app.main:app --reload

lint:
	ruff check .

fmt:
	ruff format .

typecheck:
	mypy app

test:
	pytest

test-cov:
	pytest --cov=app --cov-report=term-missing

migrate:
	alembic upgrade head

revision:
	@read -p "Message: " msg; alembic revision --autogenerate -m "$$msg"

up:
	docker compose up --build

down:
	docker compose down -v
