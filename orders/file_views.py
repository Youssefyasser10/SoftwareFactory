
import mimetypes
import os

from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET

from accounts.models import Profile
from .models import Order, Payment, FreeServiceRequest


def is_manager(user):
    if user.is_superuser:
        return True

    try:
        return user.profile.role == "manager"
    except Profile.DoesNotExist:
        return False


@login_required
@require_GET
def protected_drive_file(request, file_id):
    prefix = f"gdrive/{file_id}/"
    user = request.user
    manager = is_manager(user)

    file_field = None
    is_profile_image = False

    profile = Profile.objects.filter(
        profile_image__startswith=prefix
    ).select_related("user").first()

    if profile and (manager or profile.user_id == user.id):
        file_field = profile.profile_image
        is_profile_image = True

    if file_field is None:
        order = Order.objects.filter(
            demo_file__startswith=prefix
        ).select_related("customer").first()

        if order and (manager or order.customer_id == user.id):
            file_field = order.demo_file

    if file_field is None:
        payment = Payment.objects.filter(
            proof_image__startswith=prefix
        ).select_related("order__customer").first()

        if payment and (
            manager or payment.order.customer_id == user.id
        ):
            file_field = payment.proof_image

    if file_field is None:
        service = FreeServiceRequest.objects.filter(
            delivery_file__startswith=prefix
        ).select_related("customer").first()

        if service and (
            manager or service.customer_id == user.id
        ):
            file_field = service.delivery_file

    if file_field is None:
        raise Http404("File not found")

    filename = os.path.basename(file_field.name)
    content_type, _ = mimetypes.guess_type(filename)

    try:
        file_object = file_field.storage.open(
            file_field.name,
            "rb"
        )
    except Exception:
        raise Http404("File unavailable")

    return FileResponse(
        file_object,
        content_type=content_type or "application/octet-stream",
        as_attachment=not (
            is_profile_image or
            (content_type or "").startswith("image/")
        ),
        filename=filename,
    )
