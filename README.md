# Library Management System

Run the app with Docker Compose.

## Prerequisites

- Docker
- Docker Compose

## Start the app

From the project root, run:

```bash
docker compose up --build
```

This will build the web app and start the required services:

- PostgreSQL database
- Redis
- Django web app

The app will be available at:

```text
http://localhost:8000
```

## Default superuser credentials

The app is seeded with this default admin account:

```dotenv
SUPERUSER_USERNAME=admin
SUPERUSER_EMAIL=admin@yopmail.com
SUPERUSER_PASSWORD=Rishav@S201
```

Use these values to log in after the containers are running.

## Run in the background

```bash
docker compose up -d --build
```

## View logs

```bash
docker compose logs -f web
```

## Stop the app

```bash
docker compose down
```

To remove the database volume as well:

```bash
docker compose down -v
```

