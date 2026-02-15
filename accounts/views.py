from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden


def login_view(request):
    next_url = request.POST.get("next") or request.GET.get("next")

    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)

        if user:
            login(request, user)

            # 🔐 role based redirect
            if user.role == "ADMIN":
                return redirect("admin_panel")
            elif user.role == "EXAMINER":
                return redirect("teacher_dashboard")
            else:
                return redirect("student_dashboard")

    return render(request, "accounts/login.html")


@login_required
def admin_dashboard(request):
    if request.user.role != "ADMIN":
        return HttpResponseForbidden("Not allowed")
    return render(request, "accounts/dashboard/admin.html")


from exams.models import AuditLog

@login_required
def teacher_dashboard(request):
    if request.user.role != "EXAMINER":
        return HttpResponseForbidden("Not allowed")

    logs = AuditLog.objects.filter(user=request.user)\
                           .select_related("exam")\
                           .order_by("-timestamp")[:10]

    context = {
        "logs": logs
    }

    return render(request, "accounts/dashboard/teacher.html", context)



@login_required
def student_dashboard(request):
    if request.user.role != "STUDENT":
        return HttpResponseForbidden("Not allowed")
    return redirect("student_exam_list")



from exams.models import Exam, StudentExam, AuditLog
from django.contrib.auth import get_user_model

User = get_user_model()

@login_required
def admin_panel_view(request):
    if request.user.role != "ADMIN":
        return HttpResponseForbidden("Not allowed")

    context = {
        "exam_count": Exam.objects.count(),
        "teacher_count": User.objects.filter(role="EXAMINER").count(),
        "student_count": User.objects.filter(role="STUDENT").count(),
        "recent_logs": AuditLog.objects.order_by("-timestamp")[:10],
    }

    return render(request, "accounts/dashboard/admin_panel.html", context)


from exams.models import AuditLog

from django.core.paginator import Paginator
from django.contrib.auth import get_user_model

User = get_user_model()

@login_required
def audit_history_view(request):
    if request.user.role != "ADMIN":
        return HttpResponseForbidden("Not allowed")

    logs = AuditLog.objects.select_related("user", "exam").order_by("-timestamp")

    # 🔎 role filter
    role = request.GET.get("role")
    if role:
        logs = logs.filter(user__role=role)

    # 📄 pagination
    paginator = Paginator(logs, 15)   # 15 logs per page
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(request, "accounts/dashboard/audit_history.html", {
        "page_obj": page_obj,
        "role": role
    })



from exams.models import StudentExam

@login_required
def student_attempts_view(request):
    if request.user.role != "ADMIN":
        return HttpResponseForbidden("Not allowed")

    attempts = StudentExam.objects.select_related("student", "exam").order_by("-started_at")

    return render(request, "accounts/student_attempts.html", {"attempts": attempts})


from exams.models import Exam

@login_required
def admin_exam_list_view(request):
    if request.user.role != "ADMIN":
        return HttpResponseForbidden("Not allowed")

    exams = Exam.objects.select_related("examiner").order_by("-exam_date")

    return render(
        request,
        "accounts/dashboard/admin_exam_list.html",
        {"exams": exams},
    )
