from django.urls import path
from .views import upload_question_paper_view
from .views import view_exam_paper,take_exam_view
from .views import create_exam_view,teacher_exam_list,manage_questions_view,manage_options_view,delete_question_view
from .views import delete_option_view,student_exam_list
from exams import views
from .views import edit_question_view, teacher_results_view
urlpatterns = [
    path("upload-paper/<int:exam_id>/", upload_question_paper_view),
    path("view-paper/<int:exam_id>/", view_exam_paper),
    path("take/<int:exam_id>/", take_exam_view),
    path("create/", create_exam_view, name="create_exam"),
    path("my-exams/", teacher_exam_list, name="teacher_exam_list"),
    path("questions/<int:exam_id>/", manage_questions_view, name="manage_questions"),
    path("options/<int:question_id>/", manage_options_view, name="manage_options"),
    path("delete-question/<int:question_id>/", delete_question_view),
    path("delete-option/<int:option_id>/", delete_option_view),
    
    path("take/<int:exam_id>/", take_exam_view, name="take_exam"),
    path("available/", student_exam_list, name="student_exam_list"),
    path("edit-question/<int:question_id>/", views.edit_question_view, name="edit_question"),
    path("results/<int:exam_id>/", views.teacher_results_view, name="teacher_results"),
    path("release-results/<int:exam_id>/", views.release_results_view, name="release_results"),


]
