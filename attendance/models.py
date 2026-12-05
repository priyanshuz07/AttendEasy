from django.db import models


class Student(models.Model):
    name = models.CharField(max_length=100)
    roll_number = models.CharField("roll number", max_length=30)
    class_name = models.CharField("class", max_length=80)

    class Meta:
        ordering = ["class_name", "roll_number", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["class_name", "roll_number"],
                name="attendance_unique_roll_per_class",
                violation_error_message="A student with this roll number already exists in this class.",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.roll_number})"


class Subject(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = "P", "Present"
        ABSENT = "A", "Absent"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="marks")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="marks")
    date = models.DateField()
    status = models.CharField(max_length=1, choices=Status.choices)

    class Meta:
        ordering = ["-date", "subject__name", "student__class_name", "student__roll_number"]
        indexes = [models.Index(fields=["date", "subject"])]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "subject", "date"],
                name="attendance_unique_student_subject_date",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["P", "A"]),
                name="attendance_valid_status",
            ),
        ]

    def __str__(self):
        return f"{self.student} · {self.subject} · {self.date} · {self.get_status_display()}"
