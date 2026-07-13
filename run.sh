#!/usr/bin/env bash
set -euo pipefail

rm .env || true
cp .env.sample .env
pip3 install -r requirements.txt

echo "Waiting for database to be ready..."

python3 manage.py makemigrations
python3 manage.py migrate --noinput
python3 manage.py collectstatic --noinput

# Create default superuser from environment variables if provided
python3 manage.py create_default_superuser || true

# Start the application with Gunicorn using the project's WSGI module
python3 -m gunicorn --bind 0.0.0.0:8000 config.wsgi:application
# python3 manage.py runserver 0.0.0.0:8000