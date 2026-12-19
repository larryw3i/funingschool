from django.contrib import admin
from django.urls import include, path

from . import views

app_name = "education"

urlpatterns = [
    path(
        "update_student_profile",
        views.StudentProfileUpdateView.as_view(),
        name="update_student_profile",
    ),
    path(
        "update_teacher_profile",
        views.TeacherProfileUpdateView.as_view(),
        name="update_teacher_profile",
    ),
    path(
        "list_teachers",
        views.TeacherListView.as_view(),
        name="list_teachers",
    ),
    path(
        "list_students",
        views.StudentProfileListView.as_view(),
        name="list_students",
    ),
    path(
        "create_course",
        views.CourseCreateView.as_view(),
        name="create_course",
    ),
    path(
        "update_course/<int:pk>",
        views.CourseUpdateView.as_view(),
        name="update_course",
    ),
    path(
        "list_courses",
        views.CourseListView.as_view(),
        name="list_courses",
    ),
    path(
        "delete_course/<int:pk>",
        views.CourseDeleteView.as_view(),
        name="delete_course",
    ),
    path(
        "list_teacher_leaves",
        views.TeacherLeaveListView.as_view(),
        name="list_teacher_leaves",
    ),
    path(
        "create_teacher_leave",
        views.TeacherLeaveCreateView.as_view(),
        name="create_teacher_leave",
    ),
    path(
        "update_teacher_leave/<int:pk>",
        views.TeacherLeaveUpdateView.as_view(),
        name="update_teacher_leave",
    ),
    path(
        "review_teacher_leave/<int:pk>",
        views.TeacherLeaveReviewView.as_view(),
        name="review_teacher_leave",
    ),
    path(
        "delete_teacher_leave/<int:pk>",
        views.TeacherLeaveDeleteView.as_view(),
        name="delete_teacher_leave",
    ),
    path(
        "list_schools",
        views.SchoolListView.as_view(),
        name="list_schools",
    ),
    path(
        "create_school",
        views.SchoolCreateView.as_view(),
        name="create_school",
    ),
    path(
        "update_school/<int:pk>",
        views.SchoolUpdateView.as_view(),
        name="update_school",
    ),
    path(
        "delete_school/<int:pk>",
        views.SchoolDeleteView.as_view(),
        name="delete_school",
    ),
]

# The end.
