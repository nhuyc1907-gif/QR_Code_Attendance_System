from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("scanner/", views.scanner, name="scanner"),
    path("scan/", views.receive_qr, name="receive_qr"),
    path("list-students/", views.liststudents, name="list-students"),
    path("import-students/", views.import_students, name="import-students"),
    path("history/", views.history, name="history"),
    path("add-student/", views.add_student, name="add-student"),
    path("edit-student/<str:student_id>/", views.edit_student, name="edit-student"),
    path("delete-student/<str:student_id>/", views.delete_student, name="delete-student"),
    path("homeworks/", views.homework_list, name="homeworks"),
    path("exam/<str:homework_id>/", views.exam, name="exam"),
    path("profile/", views.profile, name="profile"),
    path("submission/<str:homework_id>/", views.submission_detail, name="submission-detail"),
]
