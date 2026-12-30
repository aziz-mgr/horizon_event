from django.shortcuts import render
from django.utils import timezone
from events.models import Event


def home(request):
    """Dashboard: homepage with live event statistics."""
    today = timezone.localdate()
    events = Event.objects.all()

    context = {
        'total_events': events.count(),
        'upcoming_events': events.filter(event_date__gte=today).count(),
        'past_events': events.filter(event_date__lt=today).count(),
    }
    return render(request, 'home.html', context)
