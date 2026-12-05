from getpass import getpass

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

from attendance.access import TEACHER_GROUP


class Command(BaseCommand):
    help = "Create a local AttendEasy teacher account."
    requires_migrations_checks = True

    def add_arguments(self, parser):
        parser.add_argument("username", help="Username for the new teacher.")

    def handle(self, *args, **options):
        user_model = get_user_model()
        teacher = user_model(username=user_model.normalize_username(options["username"]))

        try:
            teacher.full_clean(exclude=["password"])
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc

        password = getpass("Password: ")
        if password != getpass("Confirm password: "):
            raise CommandError("The passwords did not match.")
        try:
            validate_password(password, user=teacher)
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc

        teacher.set_password(password)
        try:
            with transaction.atomic():
                teacher.save()
                group, _ = Group.objects.get_or_create(name=TEACHER_GROUP)
                teacher.groups.add(group)
        except IntegrityError as exc:
            raise CommandError("The teacher could not be created. Check that the username is available.") from exc

        self.stdout.write(self.style.SUCCESS(f"Teacher '{teacher.username}' created."))
