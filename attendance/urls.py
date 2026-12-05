from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import TeacherAuthenticationForm

app_name = "attendance"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path(
        "login/",
        auth_views.LoginView.as_view(
            authentication_form=TeacherAuthenticationForm,
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("students/", views.students, name="students"),
    path("students/add/", views.student_form, name="student_add"),
    path("students/<int:pk>/edit/", views.student_form, name="student_edit"),
    path("students/<int:pk>/delete/", views.student_delete, name="student_delete"),
    path("subjects/", views.subjects, name="subjects"),
    path("mark/", views.mark, name="mark"),
    path("records/", views.records, name="records"),
]
