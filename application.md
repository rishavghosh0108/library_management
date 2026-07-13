# Library Management Application

## Project Overview

This is a Django-based Library Management application for cataloging books, managing members, checking books in and out, tracking overdue items and fines, and generating administrative reports. It includes a web interface, REST APIs, background task processing through Celery, and maintenance commands used by the app.

## Quick start with Docker

### Prerequisites

- Docker
- Docker Compose

### Run the app

From the project root:

```bash
docker compose up --build
```

This starts the application stack defined in [docker-compose.yml](docker-compose.yml):

- PostgreSQL database
- Redis cache/message broker
- Django web app

The app is available at:

```text
http://localhost:8000
```

### Useful Docker commands

View logs:

```bash
docker compose logs -f web
```

Stop the app:

```bash
docker compose down
```

Stop and remove the database volume:

```bash
docker compose down -v
```

Files of interest at the repo root: [manage.py](manage.py), [requirements.txt](requirements.txt), [Dockerfile](Dockerfile), [docker-compose.yml](docker-compose.yml), and [run.sh](run.sh).

## Architecture and Apps

- **base**: Core site pages (dashboard, authentication, notifications, reports), shared layouts, and templates.
- **books**: Book catalog models, author data, issue/return flows, serializers, and API endpoints.
- **members**: Member profiles, forms, views, and related business logic.
- **config**: Project settings, URL routing, Celery configuration, and middleware.

## Core Features and Where They Live

- **Authentication & Layout**: Login, signup, and shared UI elements are implemented in the `base` app and [templates/](templates/):
  - Templates and base UI: [templates/](templates/)
  - Views: [base/views.py](base/views.py)
  - URLs: [base/urls.py](base/urls.py)

- **Dashboard & Reports**: Dashboard behavior and reporting data live in `base`:
  - Dashboard template: [base/templates/dashboard.html](base/templates/dashboard.html)
  - Dashboard logic/tests: [base/views.py](base/views.py), [base/tests.py](base/tests.py)

- **Books Catalog**: Models, admin registration, forms, and CRUD views live in the `books` app:
  - Models and migrations: [books/models.py](books/models.py), [books/migrations/](books/migrations/)
  - Admin registration: [books/admin.py](books/admin.py)
  - Views and web UI: [books/views.py](books/views.py), templates under [templates/books/](templates/books/)
  - API endpoints and serializers: [books/api.py](books/api.py), [books/serializers.py](books/serializers.py)

- **Member Management**: Member-related behavior is handled in the `members` app:
  - Models: [members/models.py](members/models.py)
  - Views and forms: [members/views.py](members/views.py), [members/forms.py](members/forms.py)

- **Issuing / Returning / Fines**:
  - Issue/return flows and templates: [templates/books/book_issue.html](templates/books/book_issue.html), [templates/books/book_return.html](templates/books/book_return.html)
  - Fine payment UI: [templates/books/fine_pay.html](templates/books/fine_pay.html)

- **Background tasks & management commands**:
  - Celery config: [config/celery.py](config/celery.py)
  - Periodic/background tasks: [books/tasks.py](books/tasks.py)
  - Seed overdue records command: [books/management/commands/seed_overdue_book.py](books/management/commands/seed_overdue_book.py)

- **API surface**:
  - Books and members APIs: [books/api.py](books/api.py), [members/api.py](members/api.py)
  - Serializers: [books/serializers.py](books/serializers.py), [members/serializers.py](members/serializers.py)

## Templates & Static

- Shared navigation and layout: [templates/navbar.html](templates/navbar.html), [templates/sidebar.html](templates/sidebar.html)
- App-specific templates: [templates/books/](templates/books/), [templates/members/](templates/members/)
- Static assets: [static/css/](static/css/), [static/js/](static/js/), [static/images/](static/images/)

## Tests

- Unit tests are present per app: [base/tests.py](base/tests.py), [books/tests.py](books/tests.py), [members/tests.py](members/tests.py)
- Run tests inside the Docker app container:

```bash
docker compose exec web python manage.py test
```

## Development Notes

- The application is configured to run with PostgreSQL and Redis through Docker Compose.
- Environment variables are read from the shell or a local `.env` file and used by the Django app in [config/settings.py](config/settings.py).
- The web app is started via [run.sh](run.sh), which is the command used by the Docker service.

## Helpful Links

- Project URLs and top-level routing: [config/urls.py](config/urls.py)
- Project settings: [config/settings.py](config/settings.py)

If you'd like, I can expand any section (detailed model fields, API endpoints, or developer setup with environment variables and Docker). Tell me which part to expand next.
