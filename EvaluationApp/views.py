from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
import pandas as pd
from .forms import ExcelUploadForm, QuizForm
from .models import Course, Question, Quiz, Attempt, Student, Answer
import requests
import matplotlib.pyplot as plt
import io
import base64
from django.conf import settings


@login_required
def dashboard(request):
    user = request.user
    context = {}

    if user.is_professor:
        professor = user.professor_profile
        context['courses'] = professor.courses.all()
    elif user.is_student:
        student = user.student_profile
        context['courses'] = student.courses.all()
    else:
        return redirect('login')

    return render(request, 'dashboard.html', context)


def manual_logout(request):
    logout(request)
    return redirect('login')


@login_required
def course_detail(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    quizzes = course.quizzes.all()
    is_professor = request.user.is_professor and course in request.user.professor_profile.courses.all()

    context = {
        'course': course,
        'quizzes': quizzes,
        'is_professor': is_professor,
    }
    return render(request, 'course_detail.html', context)


@login_required
def upload_questions(request, course_id):
    course = get_object_or_404(Course, id=course_id)

    if not request.user.is_professor or course not in request.user.professor_profile.courses.all():
        return redirect('dashboard')

    added, updated, failed = 0, 0, 0

    if request.method == 'POST':
        form = ExcelUploadForm(request.POST, request.FILES)
        if form.is_valid():
            file = request.FILES['file']
            df = pd.read_excel(file)

            for _, row in df.iterrows():
                try:
                    qid = int(row['ID'])
                    group = str(row['Group']).strip()
                    text = str(row['Text']).strip()
                    qtype = str(row['Type']).strip().upper()
                    choices = [str(row.get(f'Choice {i}')).strip() for i in range(1, 5) if pd.notna(row.get(f'Choice {i}'))]
                    correct = str(row['Correct answer']).strip()
                    points = float(row['Points']) if pd.notna(row['Points']) else 1.0

                    if qtype == "TF":
                        correct = correct.capitalize()
                    if qtype != "MCQ":
                        choices = None

                    existing = Question.objects.filter(id=qid, course=course).first()

                    if existing:
                        changed = (
                            existing.group != group or
                            existing.text != text or
                            existing.type != qtype or
                            existing.choices != choices or
                            existing.correct_answer != correct or
                            existing.points != points
                        )
                        if changed:
                            existing.group = group
                            existing.text = text
                            existing.type = qtype
                            existing.choices = choices
                            existing.correct_answer = correct
                            existing.points = points
                            existing.full_clean()
                            existing.save()
                            updated += 1
                    else:
                        q = Question(
                            id=qid,
                            course=course,
                            group=group,
                            text=text,
                            type=qtype,
                            choices=choices,
                            correct_answer=correct,
                            points=points
                        )
                        q.full_clean()
                        q.save()
                        added += 1

                except Exception as e:
                    print(f"Error processing question {row.get('ID')}: {e}")
                    failed += 1

            return render(request, 'upload_summary.html', {
                'course': course,
                'added': added,
                'updated': updated,
                'failed': failed
            })
    else:
        form = ExcelUploadForm()

    return render(request, 'upload_questions.html', {'form': form, 'course': course})


@login_required
def create_quiz(request, course_id):
    course = get_object_or_404(Course, id=course_id)

    if not request.user.is_professor or course not in request.user.professor_profile.courses.all():
        return redirect('dashboard')

    if request.method == 'POST':
        form = QuizForm(request.POST)
        form.fields['questions'].queryset = course.questions.all()

        if form.is_valid():
            if 'preview' in request.POST:
                return render(request, 'quiz_preview.html', {
                    'form': form,
                    'course': course,
                    'title': form.cleaned_data['title'],
                    'questions': form.cleaned_data['questions']
                })
            else:
                quiz = form.save(commit=False)
                quiz.course = course
                quiz.save()
                form.save_m2m()
                return redirect('course_detail', course_id=course.id)
    else:
        form = QuizForm()
        form.fields['questions'].queryset = course.questions.all()

    return render(request, 'create_quiz.html', {'form': form, 'course': course})


@login_required
def quiz_detail(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    user = request.user
    questions = quiz.questions.all()
    total_points = sum(q.points for q in questions)

    is_professor = user.is_professor
    attempt = None
    feedback_items = []

    if not is_professor:
        try:
            student = Student.objects.get(user=user)
            attempt = Attempt.objects.filter(quiz=quiz, student=student).first()
            if attempt and attempt.feedback:
                feedback_items = attempt.feedback
        except Student.DoesNotExist:
            pass

    student_attempts = []
    score_image = None

    if is_professor:
        student_attempts = Attempt.objects.filter(quiz=quiz).select_related('student__user')

        scores = [a.score for a in student_attempts if a.score is not None]
        if scores:
            fig, ax = plt.subplots(figsize=(6, 4))
            ax.hist(scores, bins=range(0, 101, 10), color='#4CAF50', edgecolor='black')
            ax.set_title('Score Distribution')
            ax.set_xlabel('Score (%)')
            ax.set_ylabel('Number of Students')
            ax.set_xticks(range(0, 101, 10))
            plt.tight_layout()

            buffer = io.BytesIO()
            plt.savefig(buffer, format='png')
            buffer.seek(0)
            score_image = base64.b64encode(buffer.getvalue()).decode()
            buffer.close()
            plt.close()

    context = {
        'quiz': quiz,
        'questions': questions,
        'total_points': total_points,
        'attempt': attempt,
        'feedback_items': feedback_items,
        'is_professor': is_professor,
        'student_attempts': student_attempts,
        'score_image': score_image,
    }

    return render(request, 'quiz_detail.html', context)


@login_required
def preview_quiz(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    if not request.user.is_professor:
        return redirect('dashboard')

    questions = quiz.questions.all().order_by('id')
    current_index = int(request.GET.get("q", 0))

    if request.method == 'POST':
        if "goto" in request.POST:
            target_index = int(request.POST["goto"])
            return redirect(f"{request.path}?q={target_index}")
        elif "next" in request.POST and current_index < len(questions) - 1:
            return redirect(f"{request.path}?q={current_index + 1}")
        elif "prev" in request.POST and current_index > 0:
            return redirect(f"{request.path}?q={current_index - 1}")

    return render(request, 'quiz_run.html', {
        'quiz': quiz,
        'questions': questions,
        'is_preview': True,
        'answers': {},
        'current_index': current_index
    })


@login_required
def start_quiz(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)

    try:
        student = Student.objects.get(user=request.user)
    except Student.DoesNotExist:
        return redirect('dashboard')

    questions = quiz.questions.all().order_by('id')
    current_index = int(request.GET.get("q", 0))

    answers = request.session.get('quiz_answers', {})

    if request.method == 'POST':
        current_question = questions[current_index]
        key = f"question_{current_question.id}"
        value = request.POST.get(key, "").strip()

        if value:
            answers[str(current_question.id)] = value
            request.session['quiz_answers'] = answers
            request.session.modified = True

        if "goto" in request.POST:
            target_index = int(request.POST["goto"])
            return redirect(f"{request.path}?q={target_index}")
        elif "next" in request.POST and current_index < len(questions) - 1:
            return redirect(f"{request.path}?q={current_index + 1}")
        elif "prev" in request.POST and current_index > 0:
            return redirect(f"{request.path}?q={current_index - 1}")
        elif "finish" in request.POST:
            return redirect('submit_quiz', quiz_id=quiz.id)

    return render(request, 'quiz_run.html', {
        'quiz': quiz,
        'questions': questions,
        'is_preview': False,
        'answers': answers,
        'current_index': current_index
    })


@login_required
def submit_quiz(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    try:
        student = Student.objects.get(user=request.user)
    except Student.DoesNotExist:
        return redirect('dashboard')

    attempt, created = Attempt.objects.get_or_create(quiz=quiz, student=student)
    answers = request.session.get('quiz_answers', {})

    total_points = 0
    earned_points = 0

    for q in quiz.questions.all():
        user_answer = answers.get(str(q.id), "").strip().lower()
        correct = q.correct_answer.strip().lower()
        total_points += q.points

        if user_answer == correct:
            earned_points += q.points

    score = round((earned_points / total_points) * 100, 2) if total_points > 0 else 0

    feedback_input = []
    for q in quiz.questions.all():
        user_answer = answers.get(str(q.id), "").strip()
        correct = q.correct_answer.strip()
        is_correct = user_answer.lower() == correct.lower()
        feedback_input.append({
            "group": q.group,
            "text": q.text,
            "student_answer": user_answer,
            "correct_answer": correct,
            "is_correct": is_correct
        })

    prompt = ("Generate personalized feedback based on quiz results.\n\n")
    for item in feedback_input:
        prompt += f"Group: {item['group']}\nQuestion: {item['text']}\nStudent Answer: {item['student_answer']}\nCorrect: {item['is_correct']}\n\n"
    prompt += (
        "For each unique group, generate one sentence of feedback. "
        "Format each section like this: Group Name: Feedback sentence."
    )

    for q in quiz.questions.all():
        user_answer = answers.get(str(q.id), "").strip()
        Answer.objects.create(
            attempt=attempt,
            question=q,
            student_answer=user_answer
        )

    feedback_text = generate_feedback(prompt)
    attempt.feedback = feedback_text
    attempt.score = score
    attempt.save()

    request.session.pop('quiz_answers', None)

    return redirect('quiz_detail', quiz_id=quiz.id)


def generate_feedback(prompt):
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
    headers = {
        "Content-Type": "application/json",
        "X-goog-api-key": settings.API_KEY
    }
    data = {
        "contents": [
            {
                "parts": [
                    {
                        "text": prompt
                    }
                ]
            }
        ]
    }

    try:
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        result = response.json()
        return result["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        print("Error:", e)
        return "Feedback generation failed. Please review your answers with a professor."


@login_required
def review_attempt(request, attempt_id):
    attempt = get_object_or_404(Attempt, id=attempt_id)

    user = request.user
    is_professor = user.is_professor and attempt.quiz.course in user.professor_profile.courses.all()
    is_owner = not user.is_professor and attempt.student.user == user

    if not (is_professor or is_owner):
        return redirect('dashboard')

    answers = attempt.answers.select_related('question')
    review_data = []

    for answer in answers:
        q = answer.question
        review_data.append({
            "question": q,
            "student_answer": answer.student_answer,
            "correct_answer": q.correct_answer,
            "is_correct": answer.is_correct(),
            "earned_points": q.points if answer.is_correct() else 0,
        })

    return render(request, 'review_attempt.html', {
        'attempt': attempt,
        'review_data': review_data,
        'is_professor': is_professor,
    })

