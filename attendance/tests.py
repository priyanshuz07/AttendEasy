from datetime import date, timedelta
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from .access import TEACHER_GROUP
from .models import Attendance, Student, Subject
from .views import attendance_rate


class AccessTests(TestCase):
    def setUp(self):
        self.user_model = get_user_model()
        self.password = "Cobalt-Walnut-Horizon-958"

    def test_teachers_can_log_in_and_out_with_portal_cookies(self):
        with patch("attendance.management.commands.createteacher.getpass", return_value=self.password):
            call_command("createteacher", "fixture-teacher", verbosity=0)

        client = Client(enforce_csrf_checks=True)
        login_url = reverse("attendance:login")
        client.get(login_url)
        response = client.post(
            login_url,
            {
                "username": "fixture-teacher",
                "password": self.password,
                "csrfmiddlewaretoken": client.cookies["attendeasy_csrf"].value,
            },
        )
        self.assertRedirects(response, reverse("attendance:dashboard"))
        self.assertIn("attendeasy_session", response.cookies)
        session_cookie = response.cookies["attendeasy_session"]
        self.assertFalse(session_cookie["domain"])
        self.assertFalse(client.cookies["attendeasy_csrf"]["domain"])
        self.assertEqual(settings.SESSION_ENGINE, "django.contrib.sessions.backends.db")
        self.assertTrue(Session.objects.filter(session_key=session_cookie.value).exists())

        logout_url = reverse("attendance:logout")
        self.assertEqual(client.get(logout_url).status_code, 405)
        self.assertEqual(client.post(logout_url).status_code, 403)
        response = client.post(
            logout_url, {"csrfmiddlewaretoken": client.cookies["attendeasy_csrf"].value}
        )
        self.assertRedirects(response, login_url)
        self.assertNotIn("_auth_user_id", client.session)
        self.assertFalse(Session.objects.filter(session_key=session_cookie.value).exists())

    def test_authentication_without_teacher_membership_is_rejected(self):
        account = self.user_model.objects.create_user("other-user", password=self.password)
        login_url = reverse("attendance:login")
        response = self.client.post(login_url, {"username": account.username, "password": self.password})
        self.assertContains(response, "This account does not have teacher access.")

        self.client.force_login(account)
        mark_url = reverse("attendance:mark")
        self.assertEqual(self.client.get(mark_url).status_code, 403)
        self.assertEqual(self.client.post(mark_url).status_code, 403)
        self.assertEqual(self.client.get(reverse("attendance:records")).status_code, 403)

    def test_anonymous_users_cannot_view_or_change_attendance(self):
        path = reverse("attendance:mark")
        for response in (self.client.get(path), self.client.post(path)):
            self.assertRedirects(response, f"{reverse('attendance:login')}?next={path}")
        self.assertFalse(Attendance.objects.exists())


class AttendanceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        teacher = get_user_model().objects.create_user("fixture-teacher")
        teacher.groups.add(Group.objects.create(name=TEACHER_GROUP))
        cls.teacher = teacher
        cls.subject = Subject.objects.create(name="Computer Networks")
        cls.student = Student.objects.first()
        cls.date = date(2026, 11, 19)

    def setUp(self):
        self.client.force_login(self.teacher)

    def sheet_data(self):
        return {
            "subject": self.subject.pk,
            "date": self.date.isoformat(),
            **{f"student_{pk}": Attendance.Status.PRESENT for pk in Student.objects.values_list("pk", flat=True)},
        }

    def test_resaving_a_sheet_updates_status_without_duplicate_rows(self):
        url = reverse("attendance:mark")
        data = self.sheet_data()
        first = self.client.post(url, data)
        records_url = f"{reverse('attendance:records')}?date={self.date.isoformat()}&subject={self.subject.pk}"
        self.assertRedirects(first, records_url)
        entry = Attendance.objects.get(student=self.student, subject=self.subject, date=self.date)

        data[f"student_{self.student.pk}"] = Attendance.Status.ABSENT
        self.assertRedirects(self.client.post(url, data), records_url)

        entry.refresh_from_db()
        self.assertEqual(entry.status, Attendance.Status.ABSENT)
        self.assertEqual(Attendance.objects.count(), Student.objects.count())

    def test_database_rejects_duplicate_student_subject_and_date(self):
        fields = {"student": self.student, "subject": self.subject, "date": self.date}
        Attendance.objects.create(**fields, status=Attendance.Status.PRESENT)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Attendance.objects.create(**fields, status=Attendance.Status.ABSENT)
        self.assertEqual(Attendance.objects.filter(**fields).count(), 1)

    def test_incomplete_sheet_creates_no_records(self):
        data = self.sheet_data()
        del data[f"student_{self.student.pk}"]
        response = self.client.post(reverse("attendance:mark"), data)
        self.assertContains(response, "Choose Present or Absent for every student.")
        self.assertFalse(Attendance.objects.exists())

    def test_percentage_uses_present_marks_over_recorded_marks(self):
        def save_mark(subject, days, status):
            Attendance.objects.create(
                student=self.student, subject=subject, date=self.date + timedelta(days=days), status=status
            )

        other_subject = Subject.objects.create(name="Data Structures")
        save_mark(self.subject, 0, Attendance.Status.PRESENT)
        save_mark(self.subject, 1, Attendance.Status.ABSENT)
        save_mark(self.subject, 2, Attendance.Status.PRESENT)
        save_mark(other_subject, 0, Attendance.Status.ABSENT)
        records_url = reverse("attendance:records")

        response = self.client.get(records_url)
        summary = {student.pk: student for student in response.context["summaries"]}
        self.assertEqual(summary[self.student.pk].rate, 50.0)
        self.assertTrue(any(student.rate is None for student in summary.values()))
        self.assertContains(response, "50%")

        response = self.client.get(records_url, {"subject": self.subject.pk})
        summary = {student.pk: student for student in response.context["summaries"]}
        self.assertEqual(summary[self.student.pk].recorded, 3)
        self.assertEqual(summary[self.student.pk].rate, 66.7)
        self.assertContains(response, "66.7%")

        response = self.client.get(records_url, {"subject": self.subject.pk, "date": self.date})
        self.assertEqual(response.context["log_page"].paginator.count, 1)
        summary = {student.pk: student for student in response.context["summaries"]}
        self.assertEqual(summary[self.student.pk].rate, 100.0)

    def test_percentage_edge_cases(self):
        self.assertIsNone(attendance_rate(0, 0))
        self.assertEqual(attendance_rate(0, 3), 0.0)
        self.assertEqual(attendance_rate(3, 3), 100.0)
