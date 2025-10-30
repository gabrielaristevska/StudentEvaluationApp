from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models


class User(AbstractUser):
    is_student = models.BooleanField(default=False)
    is_professor = models.BooleanField(default=False)


class Student(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student_profile")
    index = models.CharField(max_length=20, unique=True)
    year = models.IntegerField()

    def __str__(self):
        return f"{self.user.first_name} {self.user.last_name} ({self.index})"


class Professor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="professor_profile")

    def __str__(self):
        return f"Prof. {self.user.first_name} {self.user.last_name}"


class Course(models.Model):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20, unique=True)

    students = models.ManyToManyField(Student, related_name="courses", blank=True)
    professors = models.ManyToManyField(Professor, related_name="courses", blank=True)

    def __str__(self):
        return self.name


class Question(models.Model):
    QUESTION_TYPES = [
        ("TF", "True/False"),
        ("MCQ", "Multiple Choice"),
        ("FIB", "Fill in Blank"),
    ]

    id = models.IntegerField(primary_key=True)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="questions")
    group = models.CharField(max_length=100)
    text = models.TextField()
    type = models.CharField(max_length=3, choices=QUESTION_TYPES)
    choices = models.JSONField(blank=True, null=True)
    correct_answer = models.TextField()
    points = models.FloatField(default=1)

    def clean(self):
        if self.type == "MCQ" and not self.choices:
            raise ValidationError("MCQ questions must have choices.")
        if self.type != "MCQ" and self.choices:
            raise ValidationError("Only MCQ questions can have choices.")
        if self.type == "TF" and self.correct_answer not in ["True", "False"]:
            raise ValidationError("True/False questions must have 'True' or 'False' as correct_answer.")
        if self.points <= 0:
            raise ValidationError("Question points must be greater than 0.")

    def __str__(self):
        return f"{self.text[:50]}"


class Quiz(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="quizzes")
    title = models.CharField(max_length=200)
    questions = models.ManyToManyField(Question, related_name="quizzes")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.course.name})"


class Attempt(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="attempts")
    score = models.FloatField(default=0)
    feedback = models.TextField(blank=True)
    taken_at = models.DateTimeField(auto_now_add=True)

    def calculate_score(self):
        answers = self.answers.all()
        if not answers.exists():
            return 0
        total_points = sum(answer.question.points for answer in answers)
        earned_points = sum(answer.question.points for answer in answers if answer.is_correct())
        return (earned_points / total_points) * 100

    def __str__(self):
        return f"{self.student} - {self.quiz} ({self.score})"


class Answer(models.Model):
    attempt = models.ForeignKey(Attempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    student_answer = models.TextField()

    def clean(self):
        q_type = self.question.type
        if q_type == "TF" and self.student_answer not in ["True", "False"]:
            raise ValidationError("Answer must be 'True' or 'False' for TF questions.")
        if q_type == "MCQ" and self.student_answer not in self.question.choices:
            raise ValidationError("Answer must be one of the provided MCQ choices.")

    def is_correct(self):
        return str(self.student_answer).strip() == str(self.question.correct_answer).strip()

    def __str__(self):
        return f"Answer by {self.attempt.student} to {self.question}"
