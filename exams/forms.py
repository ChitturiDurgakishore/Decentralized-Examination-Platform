from django import forms
from .models import Exam

class ExamForm(forms.ModelForm):
    class Meta:
        model = Exam
        fields = [
            "title",
            "subject",
            "exam_date",
            "start_time",
            "end_time",
            "duration_minutes",   # ✅ this was missing
        ]
