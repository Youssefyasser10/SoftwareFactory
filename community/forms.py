from django import forms
from .models import Project, ProjectComment


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = [
            "title",
            "description",
            "category",
            "cover_image",
            "project_url",
            "technologies",
        ]

        labels = {
            "title": "اسم المشروع",
            "description": "وصف المشروع",
            "category": "مجال المشروع",
            "cover_image": "صورة المشروع الرئيسية",
            "project_url": "رابط المشروع",
            "technologies": "التقنيات المستخدمة",
        }

        widgets = {
            "title": forms.TextInput(attrs={
                "placeholder": "اكتب اسم مشروعك",
            }),
            "description": forms.Textarea(attrs={
                "placeholder": "احكي لنا عن مشروعك وفكرته...",
                "rows": 6,
            }),
            "category": forms.Select(),
            "cover_image": forms.ClearableFileInput(),
            "project_url": forms.URLInput(attrs={
                "placeholder": "https://example.com",
            }),
            "technologies": forms.TextInput(attrs={
                "placeholder": "Python, Django, HTML, CSS",
            }),
        }

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if len(title) < 3:
            raise forms.ValidationError(
                "اسم المشروع يجب ألا يقل عن 3 أحرف."
            )
        return title

    def clean_description(self):
        description = self.cleaned_data["description"].strip()
        if len(description) < 20:
            raise forms.ValidationError(
                "اكتب وصفًا للمشروع لا يقل عن 20 حرفًا."
            )
        return description


class ProjectCommentForm(forms.ModelForm):
    class Meta:
        model = ProjectComment
        fields = ["content"]

        labels = {
            "content": "تعليقك",
        }

        widgets = {
            "content": forms.Textarea(attrs={
                "placeholder": "اكتب تعليقًا مفيدًا ومحترمًا...",
                "rows": 3,
                "maxlength": 2000,
            }),
        }

    def clean_content(self):
        content = self.cleaned_data["content"].strip()
        if len(content) < 2:
            raise forms.ValidationError(
                "التعليق قصير جدًا."
            )
        return content