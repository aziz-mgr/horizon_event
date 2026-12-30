from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Event(models.Model):
    title = models.CharField(max_length=200)
    category = models.CharField(max_length=100)
    organizer = models.CharField(max_length=150)
    location = models.CharField(max_length=200)
    event_date = models.DateField()
    capacity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    description = models.TextField()
    poster = models.ImageField(upload_to='posters/', blank=True, null=True)

    class Meta:
        ordering = ['event_date', 'title']
        constraints = [
            models.CheckConstraint(
                condition=Q(capacity__gt=0),
                name='event_capacity_greater_than_zero',
            ),
        ]

    def __str__(self):
        return self.title

    @property
    def is_upcoming(self):
        """True when the event takes place today or later."""
        return self.event_date >= timezone.localdate()
