# Library Management Application

## Project Overview

This is a Django-based Library Management application that provides basic library workflows: cataloging books, managing members, issuing and returning books, tracking overdue items and fines, and administrative reporting. It includes a web UI, basic REST APIs, background task support via Celery, and management commands for maintenance tasks.

## Quick start

- Install dependencies: `pip install -r requirements.txt`
- Run migrations: `python manage.py migrate`
- Create a superuser: `python manage.py createsuperuser`
- Start the dev server: `python manage.py runserver`

Files of interest at the repo root: `manage.py`, `requirements.txt`, `db.sqlite3` (dev DB).

## Architecture and Apps

- **base**: Core site pages (dashboard, authentication, notifications, reports) and common templates.
- **books**: Book/catalog models, author handling, book issue/return flows, serializers and API endpoints.
- **members**: Member profiles, member management forms and views.
- **config**: Project configuration (settings, URL routing, Celery, ASGI/WSGI), context processors, and project-level models.

## Core Features and Where They Live

- **Authentication & Layout**: Login, signup, and base templates are implemented in the `base` app and shared `templates/`:
  - Templates and base UI: [templates/](templates/)
  - Views: [base/views.py](base/views.py)
  - URLs: [base/urls.py](base/urls.py)

- **Dashboard & Reports**: Dashboard page and stats APIs are in `base`:
  - Dashboard template: [base/templates/dashboard.html](base/templates/dashboard.html)
  - Dashboard views/tests: [base/views.py](base/views.py), [base/tests.py](base/tests.py)

- **Books Catalog**: Models, admin, forms, and CRUD views live in the `books` app:
  - Models and migrations: [books/models.py](books/models.py), [books/migrations/](books/migrations/)
  - Admin registration: [books/admin.py](books/admin.py)
  - Views and web UI: [books/views.py](books/views.py), templates under [templates/books/](templates/books/)
  - API endpoints/serializers: [books/api.py](books/api.py), [books/serializers.py](books/serializers.py)

- **Member Management**: Member-related models, forms and views live in the `members` app:
  - Models: [members/models.py](members/models.py)
  - Views and forms: [members/views.py](members/views.py), [members/forms.py](members/forms.py)

- **Issuing / Returning / Fines**:
  - Issue/return views and templates: [templates/books/book_issue.html](templates/books/book_issue.html), [templates/books/book_return.html](templates/books/book_return.html)
  - Fine payment UI: [templates/books/fine_pay.html](templates/books/fine_pay.html)

- **Background tasks & management commands**:
  - Celery config: [config/celery.py](config/celery.py)
  - Periodic/background tasks: [books/tasks.py](books/tasks.py)
  - Management command to seed overdue books: [books/management/commands/seed_overdue_book.py](books/management/commands/seed_overdue_book.py)

- **API surface**:
  - Books and members API modules: [books/api.py](books/api.py), [members/api.py](members/api.py)
  - Serializers: [books/serializers.py](books/serializers.py), [members/serializers.py](members/serializers.py)

## Templates & Static

- Shared navigation and layout: [templates/navbar.html](templates/navbar.html), [templates/sidebar.html](templates/sidebar.html)
- App-specific templates: [templates/books/](templates/books/), [templates/members/](templates/members/)
- Static assets: [static/css/](static/css/), [static/js/](static/js/), [static/images/](static/images/)

## Tests

- Unit tests are present per-app: [base/tests.py](base/tests.py), [books/tests.py](books/tests.py), [members/tests.py](members/tests.py). Run tests with `python manage.py test`.

## Development Notes

- The project uses SQLite for local development (`db.sqlite3`) but can be configured for other DBs in `config/settings.py`.
- Use the Django admin site (create a superuser) for quick data inspection and management.
- Review `config/` for environment-specific settings and Celery integration.

## Helpful Links

- Project URLs and top-level routing: [config/urls.py](config/urls.py)
- Project settings: [config/settings.py](config/settings.py)

If you'd like, I can expand any section (detailed model fields, API endpoints, or developer setup with environment variables and Docker). Tell me which part to expand next.
