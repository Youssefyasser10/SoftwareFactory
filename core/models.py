
import uuid
from django.db import models


class Visitor(models.Model):
    visitor_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )

    first_seen = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now=True)

    def __str__(self):
        return str(self.visitor_id)
