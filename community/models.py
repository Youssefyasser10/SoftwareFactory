from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify


class Project(models.Model):

    STATUS_CHOICES = [
        ("pending", "في انتظار المراجعة"),
        ("approved", "تمت الموافقة"),
        ("rejected", "مرفوض"),
    ]

    CATEGORY_CHOICES = [
        ("web", "مواقع الويب"),
        ("desktop", "برامج الكمبيوتر"),
        ("mobile", "تطبيقات الموبايل"),
        ("management", "برامج الإدارة"),
        ("ai", "الذكاء الاصطناعي"),
        ("design", "التصميم"),
        ("other", "أخرى"),
    ]

    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="community_projects"
    )

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField()
    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES,
        default="other"
    )

    cover_image = models.ImageField(
        upload_to="community/projects/covers/",
        blank=True,
        null=True
    )

    project_url = models.URLField(blank=True)
    technologies = models.CharField(
        max_length=500,
        blank=True,
        help_text="مثال: Python, Django, HTML, CSS"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )

    views_count = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "مشروع المجتمع"
        verbose_name_plural = "مشاريع المجتمع"

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title, allow_unicode=True) or "project"
            self.slug = base_slug

            counter = 1
            while Project.objects.filter(slug=self.slug).exclude(pk=self.pk).exists():
                self.slug = f"{base_slug}-{counter}"
                counter += 1

        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class ProjectImage(models.Model):

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="images"
    )

    image = models.ImageField(
        upload_to="community/projects/gallery/"
    )

    caption = models.CharField(max_length=200, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "صورة مشروع"
        verbose_name_plural = "صور المشاريع"

    def __str__(self):
        return f"صورة - {self.project.title}"


class ProjectLike(models.Model):

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="likes"
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="community_likes"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["project", "user"],
                name="unique_project_like"
            )
        ]

    def __str__(self):
        return f"{self.user.username} - {self.project.title}"


class ProjectComment(models.Model):

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="comments"
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="community_comments"
    )

    content = models.TextField(max_length=2000)

    is_approved = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "تعليق"
        verbose_name_plural = "تعليقات المجتمع"

    def __str__(self):
        return f"تعليق {self.user.username} على {self.project.title}"