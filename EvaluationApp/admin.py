from django.contrib import admin
from .models import User, Student, Professor, Course, Question, Quiz, Attempt, Answer


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("username", "email", "is_student", "is_professor")
    list_filter = ("is_student", "is_professor")
    search_fields = ("username", "email")


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("user", "index", "year")
    search_fields = ("user__first_name", "user__last_name", "index")


@admin.register(Professor)
class ProfessorAdmin(admin.ModelAdmin):
    list_display = ("user",)
    search_fields = ("user__first_name", "user__last_name")


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("name", "code")
    filter_horizontal = ("students", "professors")


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "course", "type", "points")
    list_filter = ("course", "type", "group")
    search_fields = ("text",)


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "created_at")
    filter_horizontal = ("questions",)


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ("quiz", "student", "score", "taken_at")
    search_fields = ("student__user__first_name", "student__user__last_name", "quiz__title")


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ("attempt", "question", "student_answer")
    search_fields = ("student_answer", "question__text")