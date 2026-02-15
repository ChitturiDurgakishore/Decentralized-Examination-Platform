import os
import tempfile
import hashlib
from blockchain.blockchain import store_on_chain
import hashlib

from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, HttpResponseForbidden
from django.views.decorators.http import require_http_methods

from .models import Exam, StudentExam, Question, StudentResponse, Option
from .forms import ExamForm
from .services import QuestionPaperService, ExamAccessService
from .utils import log_action

from storage.ipfs_service import IPFSService
from storage.encryption_service import EncryptionService
from .models import Exam, QuestionPaper

# ==============================
# Upload Question Paper
# ==============================
@login_required
def upload_question_paper_view(request, exam_id):
    if request.user.role != "EXAMINER":
        return HttpResponseForbidden("Only teachers allowed")

    exam = get_object_or_404(Exam, id=exam_id)

    if request.method == "POST" and request.FILES.get("paper"):
        file = request.FILES["paper"]

        # ✅ Upload paper using your service (IPFS + encryption etc.)
        QuestionPaperService.upload_question_paper(exam, file)

        # ✅ Create file hash for blockchain proof
        file_bytes = file.read()
        file_hash = hashlib.sha256(file_bytes).hexdigest()

        # ✅ Store proof on blockchain
        tx_hash = store_on_chain(exam.id, file_hash)

        # ✅ Save TX hash in DB
        paper = QuestionPaper.objects.get(exam=exam)
        paper.blockchain_tx_hash = tx_hash
        paper.save(update_fields=["blockchain_tx_hash"])

        # 🔐 audit log
        log_action(request, "Uploaded question paper", exam)

        print("Blockchain Paper TX:", tx_hash)

        return redirect("/exams/my-exams/")

    return render(request, "exams/upload_paper.html")



# ==============================
# View Question Paper (Student + Teacher)
# ==============================
@login_required
def view_exam_paper(request, exam_id):
    user = request.user

    if user.role not in ["STUDENT", "EXAMINER"]:
        return HttpResponseForbidden("Not allowed")

    exam = get_object_or_404(Exam, id=exam_id)

    # Students must follow time lock
    if user.role == "STUDENT":
        if not ExamAccessService.is_exam_live(exam):
            return HttpResponseForbidden("Exam not live")

    paper = exam.question_paper

    ipfs = IPFSService()

    temp_dir = tempfile.mkdtemp()
    encrypted_path = os.path.join(temp_dir, "paper_enc")
    decrypted_path = os.path.join(temp_dir, "paper.pdf")

    ipfs.download_file(paper.ipfs_cid, encrypted_path)

    EncryptionService.decrypt_file(
        encrypted_path,
        decrypted_path,
        paper.encryption_key.encode()
    )

    # mark student exam started
    if user.role == "STUDENT":
        StudentExam.objects.get_or_create(
            student=user,
            exam=exam,
            defaults={"status": "IN_PROGRESS"}
        )

    # 🔐 audit log
    log_action(request, "Viewed question paper", exam)

    return FileResponse(open(decrypted_path, "rb"), content_type="application/pdf")

from django.utils import timezone
from datetime import datetime
from django.utils import timezone
from datetime import datetime
import hashlib


from django.utils import timezone
from datetime import datetime
import hashlib

@login_required
@require_http_methods(["GET", "POST"])
def take_exam_view(request, exam_id):
    user = request.user

    if user.role != "STUDENT":
        return HttpResponseForbidden("Only students allowed")

    exam = get_object_or_404(Exam, id=exam_id)

    # 🔒 TIME LOCK
    now = timezone.localtime()
    exam_start = timezone.make_aware(datetime.combine(exam.exam_date, exam.start_time))
    exam_end = timezone.make_aware(datetime.combine(exam.exam_date, exam.end_time))

    if now < exam_start:
        return HttpResponseForbidden("Exam not started yet")
    if now > exam_end:
        return HttpResponseForbidden("Exam closed")

    # get attempt
    student_exam, created = StudentExam.objects.get_or_create(
        student=user,
        exam=exam
    )

    # ❌ already submitted → never allow again
    if student_exam.status == "SUBMITTED":
        return HttpResponseForbidden("You already submitted this exam.")

    # ❌ user left earlier → auto submit immediately
    if student_exam.status == "IN_PROGRESS" and request.method == "GET":
        student_exam.status = "SUBMITTED"
        student_exam.submitted_at = timezone.now()
        student_exam.save()
        log_action(request, "Auto-submitted exam on exit", exam)
        return HttpResponseForbidden("Exam session expired and submitted.")

    # mark start on first entry
    if student_exam.status == "NOT_STARTED":
        student_exam.status = "IN_PROGRESS"
        student_exam.started_at = timezone.now()
        student_exam.save()

    questions = Question.objects.filter(exam=exam).prefetch_related("option_set")

    # ================= POST SUBMISSION =================
    if request.method == "POST":

        # prevent double submission
        if student_exam.status == "SUBMITTED":
            return HttpResponseForbidden("Already submitted.")

        answer_blob = ""

        for q in questions:
            key = f"q_{q.id}"

            # MCQ
            if q.question_type == "MCQ":
                opt_id = request.POST.get(key)
                if opt_id:
                    opt = Option.objects.get(id=opt_id)
                    StudentResponse.objects.update_or_create(
                        student=user,
                        question=q,
                        defaults={"selected_option": opt, "text_answer": None}
                    )
                    answer_blob += str(opt.id)

            # NAT
            elif q.question_type == "NAT":
                value = request.POST.get(key, "")
                StudentResponse.objects.update_or_create(
                    student=user,
                    question=q,
                    defaults={"text_answer": value, "selected_option": None}
                )
                answer_blob += value

        # tamper hash
        hash_value = hashlib.sha256(answer_blob.encode()).hexdigest()
        print("Answer Hash:", hash_value)

        # scoring
        score = 0
        for q in questions:
            resp = StudentResponse.objects.filter(student=user, question=q).first()
            if not resp:
                continue

            if q.question_type == "MCQ":
                if resp.selected_option and resp.selected_option.is_correct:
                    score += q.marks

            elif q.question_type == "NAT":
                if resp.text_answer and q.correct_answer:
                    if resp.text_answer.strip() == q.correct_answer.strip():
                        score += q.marks

        # finalize submission
        student_exam.status = "SUBMITTED"
        student_exam.submitted_at = timezone.now()
        student_exam.marks_obtained = score
        student_exam.save()

        log_action(request, "Submitted exam answers", exam)

        return render(request, "exams/submitted.html")

    # ================= LOAD EXAM PAGE =================
    return render(
        request,
        "exams/take_exam.html",
        {"exam": exam, "questions": questions}
    )


# ==============================
# Create Exam (Teacher)
# ==============================
@login_required
def create_exam_view(request):
    if request.user.role != "EXAMINER":
        return HttpResponseForbidden("Only teachers allowed")

    if request.method == "POST":
        form = ExamForm(request.POST)
        if form.is_valid():
            exam = form.save(commit=False)
            exam.examiner = request.user
            exam.save()

            # 🔐 audit log
            log_action(request, "Created exam", exam)

            return redirect("/exams/my-exams/")
    else:
        form = ExamForm()

    return render(request, "exams/create_exam.html", {"form": form})


# ==============================
# Teacher Exam List
# ==============================
from django.utils import timezone

@login_required
def teacher_exam_list(request):
    if request.user.role != "EXAMINER":
        return HttpResponseForbidden("Not allowed")

    exams = Exam.objects.filter(examiner=request.user).order_by("-created_at")

    logs = AuditLog.objects.filter(user=request.user)\
                           .select_related("exam")\
                           .order_by("-timestamp")[:10]

    return render(
        request,
        "exams/teacher_exam_list.html",
        {
            "exams": exams,
            "logs": logs,
            "now": timezone.localtime(),   # 👈 needed
        }
    )



from django.forms import modelform_factory
from .models import Question, Option, AuditLog, Exam
from django.shortcuts import get_object_or_404, redirect, render
from django.http import HttpResponseForbidden
from django.contrib.auth.decorators import login_required

@login_required
def manage_questions_view(request, exam_id):

    exam = get_object_or_404(Exam, id=exam_id)

    # ⏱ check exam end time
    now = timezone.localtime()
    exam_end = timezone.make_aware(
        datetime.combine(exam.exam_date, exam.end_time)
    )

    # ✅ Role logic
    if request.user.role == "EXAMINER":
        allow_edit = True

    elif request.user.role == "ADMIN":
        # admin only after exam ends
        if now > exam_end:
            allow_edit = False   # read‑only mode
        else:
            return HttpResponseForbidden("Admin can view only after exam ends")

    else:
        return HttpResponseForbidden("Not allowed")

    QuestionForm = modelform_factory(
        Question,
        fields=["text", "question_type", "marks", "correct_answer"]
    )

    # ✋ block POST for admin (read‑only)
    if request.method == "POST" and not allow_edit:
        return HttpResponseForbidden("Admin cannot modify questions")

    if request.method == "POST":
        form = QuestionForm(request.POST)
        if form.is_valid():
            q = form.save(commit=False)
            q.exam = exam
            q.save()
            log_action(request, "Added question", exam)
            return redirect(f"/exams/questions/{exam.id}/")
    else:
        form = QuestionForm()

    questions = Question.objects.filter(exam=exam)

    logs = AuditLog.objects.filter(user=request.user)\
        .select_related("exam")\
        .order_by("-timestamp")[:10]

    return render(
        request,
        "exams/manage_questions.html",
        {
            "exam": exam,
            "form": form if allow_edit else None,  # hide form for admin
            "questions": questions,
            "logs": logs,
            "read_only": not allow_edit,  # optional flag for template
        },
    )



from django.forms import modelform_factory

@login_required
def manage_options_view(request, question_id):
    if request.user.role != "EXAMINER":
        return HttpResponseForbidden("Only teachers allowed")

    question = get_object_or_404(Question, id=question_id)

    OptionForm = modelform_factory(
        Option,
        fields=["text", "is_correct"]
    )

    if request.method == "POST":
        form = OptionForm(request.POST)
        if form.is_valid():
            opt = form.save(commit=False)
            opt.question = question
            opt.save()
            log_action(request, "Added option", question.exam)
            return redirect(f"/exams/options/{question.id}/")
    else:
        form = OptionForm()

    options = Option.objects.filter(question=question)

    return render(
        request,
        "exams/manage_options.html",
        {"question": question, "form": form, "options": options},
    )


@login_required
def delete_question_view(request, question_id):
    if request.user.role != "EXAMINER":
        return HttpResponseForbidden()

    q = get_object_or_404(Question, id=question_id)
    exam = q.exam
    exam_id = exam.id
    q.delete()

    log_action(request, "Deleted question", exam)

    return redirect(f"/exams/questions/{exam_id}/")


@login_required
def delete_option_view(request, option_id):
    if request.user.role != "EXAMINER":
        return HttpResponseForbidden()

    opt = get_object_or_404(Option, id=option_id)
    exam = opt.question.exam
    qid = opt.question.id
    opt.delete()

    log_action(request, "Deleted option", exam)

    return redirect(f"/exams/options/{qid}/")


from django.utils import timezone


@login_required
def student_exam_list(request):
    user = request.user
    now = timezone.localtime()

    exams = Exam.objects.all().order_by("exam_date", "start_time")

    # exams already attempted by student
    attempted_ids = set(
        StudentExam.objects.filter(student=user, status="SUBMITTED")
        .values_list("exam_id", flat=True)
    )

    # 🔹 attach result PDF CID to each exam
    result_map = {r.exam_id: r.cid for r in ResultPDF.objects.all()}
    for exam in exams:
        exam.result_cid = result_map.get(exam.id)

    context = {
        "exams": exams,
        "attempted_ids": attempted_ids,
        "now": now,
    }
    return render(request, "exams/student_exam_list.html", context)


from django.shortcuts import get_object_or_404, redirect, render
from django.forms import modelform_factory
from .models import Question,ResultPDF

@login_required
def edit_question_view(request, question_id):
    question = get_object_or_404(Question, id=question_id)

    if question.question_type == "MCQ":
        fields = ["text", "marks"]
    else:
        fields = ["text", "marks", "correct_answer"]

    QuestionForm = modelform_factory(Question, fields=fields)

    if request.method == "POST":
        form = QuestionForm(request.POST, instance=question)
        if form.is_valid():
            form.save()
            return redirect("manage_questions", exam_id=question.exam.id)
    else:
        form = QuestionForm(instance=question)

    return render(request, "exams/edit_question.html", {
        "form": form,
        "question": question
    })


from django.utils import timezone
from datetime import datetime
@login_required
def teacher_results_view(request, exam_id):

    # ✅ allow BOTH roles
    if request.user.role not in ["EXAMINER", "ADMIN"]:
        return HttpResponseForbidden("Not allowed")

    exam = get_object_or_404(Exam, id=exam_id)

    attempts = StudentExam.objects.filter(
        exam=exam
    ).select_related("student")

    now = timezone.localtime()
    exam_end = timezone.make_aware(
        datetime.combine(exam.exam_date, exam.end_time)
    )

    show_marks = now > exam_end

    # ✅ ADD THIS LINE (checks if PDF exists)
    result_pdf = getattr(exam, "result_pdf", None)

    return render(request, "exams/teacher_results.html", {
        "exam": exam,
        "attempts": attempts,
        "show_marks": show_marks,
        "result_pdf": result_pdf   # ✅ ADD THIS
    })

from django.shortcuts import get_object_or_404, redirect
from django.http import HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from io import BytesIO
from reportlab.pdfgen import canvas
import tempfile

from .models import Exam, StudentExam, ResultPDF
from storage.ipfs_service import IPFSService
from blockchain.blockchain import store_on_chain


@login_required
def release_results_view(request, exam_id):

    if request.user.role != "ADMIN":
        return HttpResponseForbidden("Only admin allowed")

    exam = get_object_or_404(Exam, id=exam_id)

    # ✅ prevent duplicate generation
    if hasattr(exam, "result_pdf"):
        return redirect("teacher_results", exam_id=exam.id)

    attempts = StudentExam.objects.filter(exam=exam).select_related("student")

    # ---- generate PDF ----
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)

    pdf.drawString(100, 800, f"Final Results - {exam.title}")
    y = 760

    for a in attempts:
        marks = a.marks_obtained if a.marks_obtained is not None else "Pending"
        pdf.drawString(100, y, f"{a.student.username} - {marks}")
        y -= 20

    pdf.save()
    buffer.seek(0)

    # ---- save PDF temporarily to disk ----
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(buffer.getvalue())
        tmp_path = tmp.name

    # ---- upload to IPFS ----
    cid = IPFSService().upload_file(tmp_path)

    # ---- blockchain proof ----
    tx_hash = store_on_chain(exam.id, cid)

    # ---- DB save ----
    ResultPDF.objects.create(
        exam=exam,
        cid=cid,
        tx_hash=tx_hash
    )

    return redirect("teacher_results", exam_id=exam.id)

