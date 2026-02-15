from django.contrib import admin
from .models import Exam, QuestionPaper, StudentExam, AnswerSheet

admin.site.register(Exam)
admin.site.register(QuestionPaper)
admin.site.register(StudentExam)
admin.site.register(AnswerSheet)

from .models import AuditLog
admin.site.register(AuditLog)
