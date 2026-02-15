from django.urls import path
from .views import login_view, admin_dashboard, teacher_dashboard, student_dashboard
from .views import admin_panel_view, audit_history_view, student_attempts_view,admin_exam_list_view
urlpatterns = [
    path("login/", login_view, name="login"),
   
    path("dashboard/teacher/", teacher_dashboard, name="teacher_dashboard"),
    path("dashboard/student/", student_dashboard, name="student_dashboard"),
    path("panel/", admin_panel_view, name="admin_panel"),
    path("audit/", audit_history_view, name="audit_history"),
    path("attempts/", student_attempts_view, name="student_attempts"),
    path("exams/", admin_exam_list_view, name="admin_exam_list"),

    
]
