from django.shortcuts import render, redirect
from django.contrib import messages
from .models import ContactMessage
def home(request):
    return render(request, 'home.html')
def about(request):
    return render(request, "core/about.html")


def contact(request):
    return render(request, "core/contact.html")
def contact(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        email = request.POST.get("email", "").strip()
        subject = request.POST.get("subject", "").strip()
        message = request.POST.get("message", "").strip()

        if not all([name, email, subject, message]):
            messages.error(request, "من فضلك املأ جميع البيانات.")
        else:
            try:
                ContactMessage.objects.create(
                    name=name,
                    email=email,
                    subject=subject,
                    message=message,
                    user=request.user if request.user.is_authenticated else None
                )
                messages.success(
                    request,
                    "تم إرسال رسالتك بنجاح، شكرًا لتواصلك معنا."
                )
                return redirect("core:contact")

            except Exception:
                messages.error(
                    request,
                    "حدث خطأ أثناء إرسال الرسالة. حاول مرة أخرى."
                )

    return render(request, "core/contact.html")
from django.contrib.auth.decorators import login_required

@login_required
def my_messages(request):
    messages_list = ContactMessage.objects.filter(
        user=request.user
    ).order_by("-created_at")

    return render(
        request,
        "core/my_messages.html",
        {"messages_list": messages_list}
    )
def user_guide(request):
    return render(
        request,
        "core/user_guide.html"
    )