from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .access import is_teacher
from .models import Attendance, Student, Subject


class TeacherAuthenticationForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not is_teacher(user):
            raise forms.ValidationError(
                "This account does not have teacher access.",
                code="teacher_required",
            )


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ["name", "roll_number", "class_name"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g. Mira Desai"}),
            "roll_number": forms.TextInput(attrs={"placeholder": "e.g. CS-2401"}),
            "class_name": forms.TextInput(attrs={"placeholder": "e.g. B.Sc. CS · Year 1"}),
        }


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ["name"]
        labels = {"name": "Subject name"}
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g. Computer Networks"}),
        }


class MarkSelectionForm(forms.Form):
    date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    subject = forms.ModelChoiceField(queryset=Subject.objects.all(), empty_label="Choose a subject")


class RecordFilterForm(forms.Form):
    date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    subject = forms.ModelChoiceField(
        queryset=Subject.objects.all(),
        required=False,
        empty_label="All subjects",
    )


class AttendanceMarkForm(forms.Form):
    def __init__(self, students, saved_statuses, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.students = students
        for student in students:
            self.fields[f"student_{student.pk}"] = forms.ChoiceField(
                label=student.name,
                choices=Attendance.Status.choices,
                initial=saved_statuses.get(student.pk),
                widget=forms.RadioSelect(),
            )

    def rows(self):
        for student in self.students:
            field = self[f"student_{student.pk}"]
            present, absent = field.subwidgets
            yield {"student": student, "present": present, "absent": absent, "errors": field.errors}

    def attendance_records(self, subject, date):
        return [
            Attendance(
                student=student,
                subject=subject,
                date=date,
                status=self.cleaned_data[f"student_{student.pk}"],
            )
            for student in self.students
        ]
