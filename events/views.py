from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import EventForm
from .models import Event


def event_list(request):
    """All events, sorted by date."""
    events = Event.objects.all().order_by('event_date')
    return render(request, 'events/event_list.html', {
        'events': events,
        'today': timezone.localdate(),
    })


def upcoming_events(request):
    """Only events scheduled for today or later."""
    today = timezone.localdate()
    events = Event.objects.filter(event_date__gte=today).order_by('event_date')
    return render(request, 'events/upcoming_events.html', {
        'events': events,
        'today': today,
    })


def event_detail(request, pk):
    """Full details of one event."""
    event = get_object_or_404(Event, pk=pk)
    return render(request, 'events/event_detail.html', {
        'event': event,
        'today': timezone.localdate(),
    })


def add_event(request):
    """Create a new event."""
    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            event = form.save()
            messages.success(request, f'"{event.title}" has been added to the calendar.')
            return redirect('event_detail', pk=event.pk)
        messages.error(request, 'Please correct the errors below.')
    else:
        form = EventForm()

    return render(request, 'events/event_form.html', {
        'form': form,
        'today': timezone.localdate(),
    })


def edit_event(request, pk):
    """Modify an existing event."""
    event = get_object_or_404(Event, pk=pk)

    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES, instance=event)
        if form.is_valid():
            event = form.save()
            messages.success(request, f'"{event.title}" has been updated.')
            return redirect('event_detail', pk=event.pk)
        messages.error(request, 'Please correct the errors below.')
    else:
        form = EventForm(instance=event)

    return render(request, 'events/event_form.html', {
        'form': form,
        'event': event,
        'today': timezone.localdate(),
    })


def delete_event(request, pk):
    """Show a confirmation page on GET and delete only on POST."""
    event = get_object_or_404(Event, pk=pk)

    if request.method == 'POST':
        title = event.title
        event.delete()
        messages.success(request, f'"{title}" has been deleted.')
        return redirect('event_list')

    return render(request, 'events/event_confirm_delete.html', {
        'event': event,
        'today': timezone.localdate(),
    })
