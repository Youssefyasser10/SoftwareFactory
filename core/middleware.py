
import uuid
from django.utils import timezone
from .models import Visitor


class VisitorTrackingMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        if (
            request.method == 'GET'
            and not request.path.startswith(('/static/', '/media/', '/admin/'))
            and not request.path.startswith('/accounts/')
        ):
            visitor_id = request.COOKIES.get('visitor_id')

            try:
                visitor_id = uuid.UUID(visitor_id)
                visitor = Visitor.objects.filter(
                    visitor_id=visitor_id
                ).first()
            except (ValueError, TypeError, AttributeError):
                visitor = None

            if visitor is None:
                visitor = Visitor.objects.create()

            visitor.last_seen = timezone.now()
            visitor.save(update_fields=['last_seen'])

            if request.COOKIES.get('visitor_id') != str(visitor.visitor_id):
                response.set_cookie(
                    'visitor_id',
                    str(visitor.visitor_id),
                    max_age=60 * 60 * 24 * 365,
                    httponly=True,
                    samesite='Lax',
                    secure=not request.get_host().startswith('127.0.0.1')
                    and not request.get_host().startswith('localhost')
                )

        return response
