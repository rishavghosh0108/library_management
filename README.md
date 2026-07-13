# Library Management System

This project can be started end-to-end with Docker Compose. The setup starts PostgreSQL and the Django web app automatically, runs migrations, and exposes the app on port 8000.

## Quick start

### 1. Prerequisites
- Docker Desktop or Docker Engine with Compose
- Git

### 2. Create the environment file
Copy the sample environment file:

```bash
cp .env.sample .env
```

The sample file already contains the defaults for the Docker setup.

### 3. Start everything
From the project root, run:

```bash
docker compose up -d --build
```

This will:
- start a PostgreSQL container
- build the Django app container
- run database migrations
- start the web server on http://127.0.0.1:8000

### 4. Open the app
Visit:

```text
http://127.0.0.1:8000
```

## Useful commands

View logs:

```bash
docker compose logs -f web
```

Stop everything:

```bash
docker compose down
```

Stop everything and remove the database volume:

```bash
docker compose down -v
```

## Local development without Docker
If you want to run the app directly on your machine instead of in Docker:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

