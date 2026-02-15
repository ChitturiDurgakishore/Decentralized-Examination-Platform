from django.db import models
from django.conf import settings

User = settings.AUTH_USER_MODEL


# =========================
# Exam Model
# =========================
class Exam(models.Model):
    title = models.CharField(max_length=255)
    subject = models.CharField(max_length=255)
    examiner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="created_exams")

    exam_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    duration_minutes = models.IntegerField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.subject}"


# =========================
# Question Paper Model
# =========================
class QuestionPaper(models.Model):
    exam = models.OneToOneField(Exam, on_delete=models.CASCADE, related_name="question_paper")

    ipfs_cid = models.CharField(max_length=255)
    blockchain_tx_hash = models.CharField(max_length=255, blank=True, null=True)

    encryption_key = models.TextField(blank=True, null=True)

    upload_time = models.DateTimeField(auto_now_add=True)
    is_released = models.BooleanField(default=False)

    def __str__(self):
        return f"Paper for {self.exam.title}"


# =========================
# Student Exam Tracking
# =========================
class StudentExam(models.Model):
    STATUS_CHOICES = (
        ("NOT_STARTED", "Not Started"),
        ("IN_PROGRESS", "In Progress"),
        ("SUBMITTED", "Submitted"),
    )

    student = models.ForeignKey(User, on_delete=models.CASCADE)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)

    started_at = models.DateTimeField(blank=True, null=True)
    submitted_at = models.DateTimeField(blank=True, null=True)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="NOT_STARTED")
    marks_obtained = models.FloatField(null=True, blank=True)

    def __str__(self):
        return f"{self.student} - {self.exam}"


# =========================
# Answer Sheet Model
# =========================
class AnswerSheet(models.Model):
    student_exam = models.OneToOneField(StudentExam, on_delete=models.CASCADE, related_name="answer_sheet")

    ipfs_cid = models.CharField(max_length=255)
    blockchain_tx_hash = models.CharField(max_length=255, blank=True, null=True)

    submitted_at = models.DateTimeField(auto_now_add=True)

    marks_obtained = models.FloatField(blank=True, null=True)
    evaluated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="evaluated_sheets"
    )

    def __str__(self):
        return f"Answer - {self.student_exam}"


class Question(models.Model):
    QUESTION_TYPES = (
        ('MCQ', 'MCQ'),
        ('NAT', 'Numerical'),
    )

    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)
    text = models.TextField()
    question_type = models.CharField(max_length=3, choices=QUESTION_TYPES)
    correct_answer = models.CharField(max_length=50, blank=True, null=True)

    marks = models.IntegerField(default=1)   # ⭐ add this


class Option(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    text = models.CharField(max_length=300)
    is_correct = models.BooleanField(default=False)

class StudentResponse(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_option = models.ForeignKey(Option, null=True, blank=True, on_delete=models.CASCADE)
    text_answer = models.TextField(null=True, blank=True)

    class Meta:
        unique_together = ('student', 'question')


from django.conf import settings

class AuditLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    action = models.CharField(max_length=255)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} - {self.action} - {self.timestamp}"


class ResultPDF(models.Model):
    exam = models.OneToOneField(Exam, on_delete=models.CASCADE, related_name="result_pdf")

    cid = models.CharField(max_length=255)
    tx_hash = models.CharField(max_length=255)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Result PDF for {self.exam.title}"
