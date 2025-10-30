from django import forms
from .models import Quiz, Question


class ExcelUploadForm(forms.Form):
    file = forms.FileField(label="Upload Excel File")


class QuizForm(forms.ModelForm):
    preview = forms.BooleanField(widget=forms.HiddenInput(), required=False)

    questions = forms.ModelMultipleChoiceField(
        queryset=Question.objects.none(),
        widget=forms.CheckboxSelectMultiple
    )

    class Meta:
        model = Quiz
        fields = ['title', 'questions']


