
from urllib.parse import urlsplit, urlunsplit

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import F, Q, Count, Prefetch
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .models import Project, ProjectLike, ProjectComment
from .forms import ProjectForm, ProjectCommentForm


def is_ajax(request):
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


def redirect_back_to_community(request, project):
    referer = request.META.get("HTTP_REFERER", "")

    if referer and url_has_allowed_host_and_scheme(
        referer,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        parts = urlsplit(referer)

        return redirect(
            urlunsplit((
                parts.scheme,
                parts.netloc,
                parts.path,
                parts.query,
                f"project-{project.id}",
            ))
        )

    return redirect(
        "community:project_detail",
        slug=project.slug,
    )


def comment_json_data(comment):
    avatar_url = ""

    try:
        if comment.user.profile.profile_image:
            avatar_url = comment.user.profile.profile_image.url
    except (AttributeError, ValueError):
        pass

    return {
        "id": comment.id,
        "content": comment.content,
        "username": comment.user.get_full_name() or comment.user.username,
        "avatar_url": avatar_url,
        "created_at": comment.created_at.strftime("%Y/%m/%d - %H:%M"),
    }


def community_home(request):

    approved_comments = (
        ProjectComment.objects
        .filter(is_approved=True)
        .select_related("user", "user__profile")
        .order_by("created_at")
    )

    projects = (
        Project.objects
        .filter(status="approved")
        .select_related("owner", "owner__profile")
        .prefetch_related(
            Prefetch(
                "comments",
                queryset=approved_comments,
                to_attr="approved_comments_list",
            )
        )
        .annotate(
            approved_comments_count=Count(
                "comments",
                filter=Q(comments__is_approved=True),
                distinct=True,
            ),
            likes_count=Count(
                "likes",
                distinct=True,
            ),
        )
    )

    # البحث
    search_query = request.GET.get("q", "").strip()

    if search_query:
        projects = projects.filter(
            Q(title__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(technologies__icontains=search_query)
            | Q(owner__username__icontains=search_query)
        )

    # التصنيف
    category = request.GET.get("category", "").strip()
    valid_categories = dict(Project.CATEGORY_CHOICES)

    if category in valid_categories:
        projects = projects.filter(category=category)
    else:
        category = ""

    # الترتيب
    sort = request.GET.get("sort", "newest")

    if sort == "popular":
        projects = projects.order_by("-likes_count", "-created_at")

    elif sort == "most_viewed":
        projects = projects.order_by("-views_count", "-created_at")

    elif sort == "oldest":
        projects = projects.order_by("created_at")

    else:
        sort = "newest"
        projects = projects.order_by("-created_at")

    # الصفحات
    paginator = Paginator(projects, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    # إعجابات المستخدم
    liked_project_ids = []

    if request.user.is_authenticated:
        liked_project_ids = list(
            ProjectLike.objects.filter(
                user=request.user,
                project__in=page_obj.object_list,
            ).values_list("project_id", flat=True)
        )

    context = {
        "page_obj": page_obj,
        "projects": page_obj.object_list,
        "search_query": search_query,
        "selected_category": category,
        "selected_sort": sort,
        "sort_by": sort,
        "categories": Project.CATEGORY_CHOICES,
        "liked_project_ids": liked_project_ids,
        "total_projects": paginator.count,
    }

    return render(
        request,
        "community/community_home.html",
        context,
    )


def project_detail(request, slug):

    project_queryset = (
        Project.objects
        .select_related("owner", "owner__profile")
        .prefetch_related("images")
    )

    if request.user.is_authenticated:
        project = get_object_or_404(
            project_queryset,
            Q(slug=slug) & (
                Q(status="approved") |
                Q(owner=request.user)
            )
        )
    else:
        project = get_object_or_404(
            project_queryset,
            slug=slug,
            status="approved",
        )

    Project.objects.filter(pk=project.pk).update(
        views_count=F("views_count") + 1
    )

    project.refresh_from_db()

    comments = (
        project.comments
        .filter(is_approved=True)
        .select_related("user", "user__profile")
        .order_by("created_at")
    )

    comment_form = ProjectCommentForm()

    user_liked = False

    if request.user.is_authenticated and project.status == "approved":
        user_liked = ProjectLike.objects.filter(
            project=project,
            user=request.user,
        ).exists()

    context = {
        "project": project,
        "comments": comments,
        "comment_form": comment_form,
        "user_liked": user_liked,
        "can_interact": project.status == "approved",
    }

    return render(
        request,
        "community/project_detail.html",
        context,
    )


@login_required
def create_project(request):

    if request.method == "POST":
        form = ProjectForm(
            request.POST,
            request.FILES,
        )

        if form.is_valid():
            project = form.save(commit=False)
            project.owner = request.user
            project.status = "pending"
            project.save()

            messages.success(
                request,
                "تم إرسال مشروعك بنجاح، وهو الآن في انتظار مراجعة الإدارة."
            )

            return redirect(
                "community:project_detail",
                slug=project.slug,
            )

        messages.error(
            request,
            "يرجى مراجعة البيانات المدخلة وتصحيح الأخطاء."
        )

    else:
        form = ProjectForm()

    return render(
        request,
        "community/create_project.html",
        {"form": form},
    )


@login_required
@require_POST
def toggle_like(request, project_id):

    project = get_object_or_404(
        Project,
        id=project_id,
        status="approved",
    )

    like, created = ProjectLike.objects.get_or_create(
        project=project,
        user=request.user,
    )

    if not created:
        like.delete()
        is_liked = False
    else:
        is_liked = True

    likes_count = ProjectLike.objects.filter(
        project=project
    ).count()

    if is_ajax(request):
        return JsonResponse({
            "success": True,
            "is_liked": is_liked,
            "likes_count": likes_count,
        })

    return redirect_back_to_community(request, project)


@login_required
@require_POST
def add_comment(request, project_id):

    project = get_object_or_404(
        Project,
        id=project_id,
        status="approved",
    )

    form = ProjectCommentForm(request.POST)

    if not form.is_valid():

        error_message = (
            "لم يتم إرسال التعليق. تأكد من كتابة تعليق صحيح."
        )

        if is_ajax(request):
            return JsonResponse({
                "success": False,
                "message": error_message,
            }, status=400)

        messages.error(request, error_message)
        return redirect_back_to_community(request, project)

    comment = form.save(commit=False)
    comment.project = project
    comment.user = request.user
    comment.is_approved = True
    comment.save()

    comments_count = project.comments.filter(
        is_approved=True
    ).count()

    if is_ajax(request):
        return JsonResponse({
            "success": True,
            "message": "تم نشر تعليقك بنجاح.",
            "comment": comment_json_data(comment),
            "comments_count": comments_count,
        })

    messages.success(request, "تم نشر تعليقك بنجاح.")
    return redirect_back_to_community(request, project)


@login_required
@require_POST
def edit_comment(request, comment_id):

    comment = get_object_or_404(
        ProjectComment,
        id=comment_id,
        user=request.user,
    )

    content = request.POST.get("content", "").strip()

    if len(content) < 2 or len(content) > 2000:

        error_message = (
            "التعليق يجب أن يكون بين حرفين و2000 حرف."
        )

        if is_ajax(request):
            return JsonResponse({
                "success": False,
                "message": error_message,
            }, status=400)

        messages.error(request, error_message)
        return redirect_back_to_community(
            request,
            comment.project,
        )

    comment.content = content
    comment.is_approved = True
    comment.save(
        update_fields=[
            "content",
            "is_approved",
            "updated_at",
        ]
    )

    if is_ajax(request):
        return JsonResponse({
            "success": True,
            "message": "تم تعديل تعليقك بنجاح.",
            "comment": comment_json_data(comment),
        })

    messages.success(request, "تم تعديل تعليقك بنجاح.")
    return redirect_back_to_community(
        request,
        comment.project,
    )


@login_required
@require_POST
def delete_comment(request, comment_id):

    comment = get_object_or_404(
        ProjectComment,
        id=comment_id,
        user=request.user,
    )

    project = comment.project
    deleted_comment_id = comment.id

    comment.delete()

    comments_count = project.comments.filter(
        is_approved=True
    ).count()

    if is_ajax(request):
        return JsonResponse({
            "success": True,
            "message": "تم حذف تعليقك بنجاح.",
            "comment_id": deleted_comment_id,
            "comments_count": comments_count,
        })

    messages.success(request, "تم حذف تعليقك بنجاح.")
    return redirect_back_to_community(request, project)