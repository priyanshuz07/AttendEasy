from urllib.parse import urlencode

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .access import teacher_required
from .forms import AttendanceMarkForm, MarkSelectionForm, RecordFilterForm, StudentForm, SubjectForm
from .models import Attendance, Student, Subject


def attendance_rate(present, recorded):
    if recorded:
        return round(100 * present / recorded, 1)
    return None


@teacher_required
def dashboard(request):
    totals = Attendance.objects.aggregate(
        recorded=Count("pk"),
        present=Count("pk", filter=Q(status=Attendance.Status.PRESENT)),
    )
    recent_sessions = (
        Attendance.objects.values("date", "subject_id", "subject__name")
        .annotate(
            present=Count("pk", filter=Q(status=Attendance.Status.PRESENT)),
            absent=Count("pk", filter=Q(status=Attendance.Status.ABSENT)),
        )
        .order_by("-date", "subject__name")[:5]
    )
    return render(
        request,
        "attendance/dashboard.html",
        {
            "student_count": Student.objects.count(),
            "subject_count": Subject.objects.count(),
            "recorded_count": totals["recorded"],
            "present_count": totals["present"],
            "rate": attendance_rate(totals["present"], totals["recorded"]),
            "recent_sessions": recent_sessions,
            "subjects": Subject.objects.all()[:5],
        },
    )


@teacher_required
def students(request):
    query = request.GET.get("q", "").strip()
    roster = Student.objects.all()
    if query:
        roster = roster.filter(
            Q(name__icontains=query) | Q(roll_number__icontains=query) | Q(class_name__icontains=query)
        )
    return render(request, "attendance/students.html", {"students": roster, "query": query})


@teacher_required
@require_http_methods(["GET", "POST"])
def student_form(request, pk=None):
    student = get_object_or_404(Student, pk=pk) if pk is not None else None
    form = StudentForm(request.POST if request.method == "POST" else None, instance=student)
    if request.method == "POST" and form.is_valid():
        try:
            saved = form.save()
        except IntegrityError:
            form.add_error(None, "A student with this roll number already exists in this class.")
        else:
            if student is None:
                messages.success(request, f"{saved.name} was added to the roster.")
            else:
                messages.success(request, f"{saved.name}'s record was updated.")
            return redirect("attendance:students")
    return render(request, "attendance/student_form.html", {"form": form, "student": student})


@teacher_required
@require_http_methods(["GET", "POST"])
def student_delete(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == "POST":
        student.delete()
        messages.success(request, f"{student.name} was removed from the roster.")
        return redirect("attendance:students")
    return render(request, "attendance/student_delete.html", {"student": student})


@teacher_required
@require_http_methods(["GET", "POST"])
def subjects(request):
    form = SubjectForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            subject = form.save()
        except IntegrityError:
            form.add_error("name", "A subject with this name already exists.")
        else:
            messages.success(request, f"{subject.name} was added.")
            return redirect("attendance:subjects")
    return render(
        request,
        "attendance/subjects.html",
        {
            "form": form,
            "subjects": Subject.objects.annotate(recorded=Count("marks")),
        },
    )


@teacher_required
@require_http_methods(["GET", "POST"])
def mark(request):
    posting = request.method == "POST"
    first_subject = Subject.objects.first()
    if posting or request.GET:
        selection = MarkSelectionForm(request.POST if posting else request.GET)
    elif first_subject:
        selection = MarkSelectionForm({"date": timezone.localdate(), "subject": first_subject.pk})
    else:
        selection = MarkSelectionForm(initial={"date": timezone.localdate()})

    sheet = None
    subject = None
    date = None
    roster = []
    if selection.is_valid():
        date = selection.cleaned_data["date"]
        subject = selection.cleaned_data["subject"]
        roster = list(Student.objects.all())
        saved_statuses = dict(
            Attendance.objects.filter(subject=subject, date=date).values_list("student_id", "status")
        )
        sheet = AttendanceMarkForm(roster, saved_statuses, request.POST if posting else None)
        if posting and roster and sheet.is_valid():
            try:
                Attendance.objects.bulk_create(
                    sheet.attendance_records(subject, date),
                    update_conflicts=True,
                    update_fields=["status"],
                    unique_fields=["student", "subject", "date"],
                )
            except IntegrityError:
                sheet.add_error(None, "The roster changed while saving. Load the roster and try again.")
            else:
                messages.success(request, f"Attendance saved for {len(roster)} students.")
                filters = urlencode({"date": date.isoformat(), "subject": subject.pk})
                return redirect(f"{reverse('attendance:records')}?{filters}")

    return render(
        request,
        "attendance/mark.html",
        {
            "selection": selection,
            "sheet": sheet,
            "subject": subject,
            "date": date,
            "roster_count": len(roster),
            "has_subjects": first_subject is not None,
        },
    )


@teacher_required
def records(request):
    filters = RecordFilterForm(request.GET or None)
    log = Attendance.objects.select_related("student", "subject")
    summaries = []
    if not filters.is_bound or filters.is_valid():
        date = filters.cleaned_data.get("date") if filters.is_bound else None
        subject = filters.cleaned_data.get("subject") if filters.is_bound else None
        summary_filter = Q()
        if date:
            log = log.filter(date=date)
            summary_filter &= Q(marks__date=date)
        if subject:
            log = log.filter(subject=subject)
            summary_filter &= Q(marks__subject=subject)
        summaries = list(
            Student.objects.annotate(
                recorded=Count("marks", filter=summary_filter),
                present=Count("marks", filter=summary_filter & Q(marks__status=Attendance.Status.PRESENT)),
            )
        )
        for student in summaries:
            student.rate = attendance_rate(student.present, student.recorded)
    else:
        log = log.none()

    return render(
        request,
        "attendance/records.html",
        {
            "filters": filters,
            "has_filters": bool(request.GET.get("date") or request.GET.get("subject")),
            "log_page": Paginator(log, 25).get_page(request.GET.get("page")),
            "summaries": summaries,
        },
    )
