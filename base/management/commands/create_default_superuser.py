from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
import os


class Command(BaseCommand):
    help = 'Create or update a default superuser from environment variables.'

    def handle(self, *args, **options):
        User = get_user_model()
        username = os.getenv('SUPERUSER_USERNAME') or os.getenv('DJANGO_SUPERUSER_USERNAME')
        email = os.getenv('SUPERUSER_EMAIL') or os.getenv('DJANGO_SUPERUSER_EMAIL')
        password = os.getenv('SUPERUSER_PASSWORD') or os.getenv('DJANGO_SUPERUSER_PASSWORD')

        if not username or not email or not password:
            self.stdout.write(self.style.NOTICE(
                'SUPERUSER_USERNAME, SUPERUSER_EMAIL, SUPERUSER_PASSWORD not provided; skipping superuser creation.'
            ))
            return

        try:
            user = User.objects.filter(username=username).first()
            if user:
                changed = False
                if not user.is_superuser:
                    user.is_superuser = True
                    changed = True
                if not user.is_staff:
                    user.is_staff = True
                    changed = True
                # Always ensure the password matches the provided one
                user.set_password(password)
                user.save()
                if changed:
                    self.stdout.write(self.style.SUCCESS(f'Updated existing user "{username}" to superuser.'))
                else:
                    self.stdout.write(self.style.SUCCESS(f'Superuser "{username}" already exists; password updated.'))
                return

            User.objects.create_superuser(username=username, email=email, password=password)
            self.stdout.write(self.style.SUCCESS(f'Created superuser "{username}".'))
        except Exception as exc:
            self.stderr.write(f'Error creating superuser: {exc}')
