import shutil
import tempfile
from datetime import timedelta
from io import BytesIO

from django.contrib import admin
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .models import Event


def make_image(name='poster.png'):
    """Return a small, valid PNG upload for poster tests."""
    buffer = BytesIO()
    Image.new('RGB', (40, 30), color=(4, 67, 138)).save(buffer, format='PNG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')


class EventTestDataMixin:
    @classmethod
    def setUpClass(cls):
        cls._temp_media = tempfile.mkdtemp()
        cls._media_override = override_settings(MEDIA_ROOT=cls._temp_media)
        cls._media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_override.disable()
        shutil.rmtree(cls._temp_media, ignore_errors=True)

    def create_event(self, days_from_today=5, **overrides):
        today = timezone.localdate()
        data = {
            'title': 'Test Event',
            'category': 'Conference',
            'organizer': 'HORIZON School',
            'location': 'Main Auditorium',
            'event_date': today + timedelta(days=days_from_today),
            'capacity': 100,
            'description': 'A description of the test event.',
            'poster': None,
        }
        data.update(overrides)
        return Event.objects.create(**data)


class EventModelTests(EventTestDataMixin, TestCase):
    def test_str_returns_title(self):
        event = self.create_event(title='Django Workshop')
        self.assertEqual(str(event), 'Django Workshop')

    def test_is_upcoming_for_today_and_future(self):
        self.assertTrue(self.create_event(days_from_today=0).is_upcoming)
        self.assertTrue(self.create_event(days_from_today=10).is_upcoming)
        self.assertFalse(self.create_event(days_from_today=-1).is_upcoming)

    def test_zero_capacity_is_rejected_by_model_validation(self):
        event = Event(
            title='Invalid Event',
            category='Workshop',
            organizer='Club',
            location='Lab 1',
            event_date=timezone.localdate(),
            capacity=0,
            description='No seats.',
        )
        with self.assertRaises(ValidationError):
            event.full_clean()

    def test_event_is_registered_in_admin(self):
        self.assertTrue(admin.site.is_registered(Event))


class EventUrlTests(TestCase):
    def test_urls_match_the_assignment_paths(self):
        self.assertEqual(reverse('home'), '/')
        self.assertEqual(reverse('event_list'), '/events/')
        self.assertEqual(reverse('upcoming_events'), '/events/upcoming/')
        self.assertEqual(reverse('add_event'), '/events/add/')
        self.assertEqual(reverse('event_detail', args=[1]), '/events/details/1/')
        self.assertEqual(reverse('edit_event', args=[1]), '/events/edit/1/')
        self.assertEqual(reverse('delete_event', args=[1]), '/events/delete/1/')


class HomepageTests(EventTestDataMixin, TestCase):
    def test_homepage_shows_title_description_and_navigation(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Welcome to HORIZON Events')
        self.assertContains(response, 'Ready to see what is happening at HORIZON?')
        self.assertContains(response, 'Add Event')
        self.assertContains(response, reverse('event_list'))
        self.assertContains(response, reverse('upcoming_events'))
        self.assertContains(response, reverse('add_event'))

    def test_homepage_statistics_are_dynamic(self):
        self.create_event(days_from_today=0, title='Today Event')
        self.create_event(days_from_today=7, title='Future Event')
        self.create_event(days_from_today=20, title='Later Event')
        self.create_event(days_from_today=-2, title='Past Event')
        self.create_event(days_from_today=-15, title='Old Event')

        response = self.client.get(reverse('home'))
        self.assertEqual(response.context['total_events'], 5)
        self.assertEqual(response.context['upcoming_events'], 3)
        self.assertEqual(response.context['past_events'], 2)

    def test_homepage_statistics_are_zero_with_empty_database(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.context['total_events'], 0)
        self.assertEqual(response.context['upcoming_events'], 0)
        self.assertEqual(response.context['past_events'], 0)


class EventListTests(EventTestDataMixin, TestCase):
    def test_all_events_are_sorted_by_date_with_status(self):
        later = self.create_event(days_from_today=10, title='Later Conference')
        past = self.create_event(days_from_today=-5, title='Past Seminar')
        sooner = self.create_event(days_from_today=2, title='Sooner Workshop')

        response = self.client.get(reverse('event_list'))
        self.assertEqual(response.status_code, 200)
        events = list(response.context['events'])
        self.assertEqual([e.pk for e in events], [past.pk, sooner.pk, later.pk])

        self.assertContains(response, 'Past Seminar')
        self.assertContains(response, 'Sooner Workshop')
        self.assertContains(response, 'Later Conference')
        self.assertContains(response, 'Finished')
        self.assertContains(response, 'Upcoming')
        self.assertContains(response, 'View Details', count=3)

    def test_all_events_shows_empty_state(self):
        response = self.client.get(reverse('event_list'))
        self.assertContains(response, 'No events yet')

    def test_all_events_shows_required_card_information(self):
        self.create_event(
            title='Card Event',
            category='Competition',
            location='Innovation Hall',
            capacity=80,
        )
        response = self.client.get(reverse('event_list'))
        self.assertContains(response, 'Card Event')
        self.assertContains(response, 'Competition')
        self.assertContains(response, 'Innovation Hall')
        self.assertContains(response, '80 seats')

    def test_default_poster_is_used_without_upload(self):
        self.create_event(title='No Poster Event')
        response = self.client.get(reverse('event_list'))
        self.assertContains(response, 'images/default_poster.jpg')

    def test_uploaded_poster_is_shown(self):
        event = self.create_event(title='Poster Event', poster=make_image())
        response = self.client.get(reverse('event_list'))
        self.assertContains(response, event.poster.url)


class UpcomingEventsTests(EventTestDataMixin, TestCase):
    def test_only_today_and_future_events_are_displayed(self):
        past = self.create_event(days_from_today=-1, title='Old Event')
        today = self.create_event(days_from_today=0, title='Today Event')
        future = self.create_event(days_from_today=5, title='Future Event')

        response = self.client.get(reverse('upcoming_events'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual([e.pk for e in response.context['events']], [today.pk, future.pk])
        self.assertNotContains(response, past.title)
        self.assertContains(response, today.title)
        self.assertContains(response, future.title)

    def test_empty_message_when_no_upcoming_events(self):
        self.create_event(days_from_today=-3, title='Old Event')
        response = self.client.get(reverse('upcoming_events'))
        self.assertContains(response, 'No upcoming events available')


class EventDetailTests(EventTestDataMixin, TestCase):
    def test_detail_page_shows_full_information(self):
        event = self.create_event(
            title='Detailed Conference',
            category='Conference',
            organizer='Dr. Salma Trabelsi',
            location='Main Auditorium',
            capacity=250,
            description='First paragraph.\n\nSecond paragraph.',
            poster=make_image(),
        )

        response = self.client.get(reverse('event_detail', args=[event.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Detailed Conference')
        self.assertContains(response, 'Conference')
        self.assertContains(response, 'Dr. Salma Trabelsi')
        self.assertContains(response, 'Main Auditorium')
        self.assertContains(response, '250 seats')
        self.assertContains(response, 'First paragraph.')
        self.assertContains(response, 'Second paragraph.')
        self.assertContains(response, 'Upcoming')
        self.assertContains(response, event.poster.url)
        self.assertContains(response, reverse('edit_event', args=[event.pk]))
        self.assertContains(response, reverse('delete_event', args=[event.pk]))

    def test_detail_page_marks_past_event_as_finished(self):
        event = self.create_event(days_from_today=-4, title='Finished Event')
        response = self.client.get(reverse('event_detail', args=[event.pk]))
        self.assertContains(response, 'Finished')
        self.assertNotContains(response, 'badge-upcoming')

    def test_detail_page_uses_default_poster_without_upload(self):
        event = self.create_event(title='No Poster Event')
        response = self.client.get(reverse('event_detail', args=[event.pk]))
        self.assertContains(response, 'images/default_poster.jpg')

    def test_missing_event_returns_404(self):
        response = self.client.get(reverse('event_detail', args=[9999]))
        self.assertEqual(response.status_code, 404)


class EventFormTests(EventTestDataMixin, TestCase):
    def valid_form_data(self, **overrides):
        data = {
            'title': 'New Workshop',
            'category': 'Workshop',
            'organizer': 'HORIZON Coding Club',
            'location': 'Computer Lab 3',
            'event_date': (timezone.localdate() + timedelta(days=12)).isoformat(),
            'capacity': '40',
            'description': 'A hands-on workshop.',
        }
        data.update(overrides)
        return data

    def test_add_form_page_renders_all_fields(self):
        response = self.client.get(reverse('add_event'))
        self.assertEqual(response.status_code, 200)
        for field in ['title', 'category', 'organizer', 'location', 'event_date', 'capacity', 'description', 'poster']:
            self.assertContains(response, f'name="{field}"')
        self.assertContains(response, 'enctype="multipart/form-data"')

    def test_add_event_with_valid_data_and_poster(self):
        response = self.client.post(
            reverse('add_event'),
            data={**self.valid_form_data(), 'poster': make_image()},
        )
        event = Event.objects.get()
        self.assertRedirects(response, reverse('event_detail', args=[event.pk]))
        self.assertEqual(event.title, 'New Workshop')
        self.assertEqual(event.capacity, 40)
        self.assertTrue(event.poster.name.startswith('posters/'))

    def test_add_event_without_poster_is_allowed(self):
        response = self.client.post(reverse('add_event'), data=self.valid_form_data())
        event = Event.objects.get()
        self.assertRedirects(response, reverse('event_detail', args=[event.pk]))
        self.assertFalse(event.poster)

    def test_add_event_rejects_zero_capacity(self):
        response = self.client.post(
            reverse('add_event'),
            data=self.valid_form_data(capacity='0'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Event.objects.count(), 0)
        self.assertIn('capacity', response.context['form'].errors)

    def test_add_event_rejects_negative_capacity(self):
        response = self.client.post(
            reverse('add_event'),
            data=self.valid_form_data(capacity='-5'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Event.objects.count(), 0)
        self.assertIn('capacity', response.context['form'].errors)

    def test_add_event_rejects_missing_required_fields(self):
        response = self.client.post(reverse('add_event'), data={})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Event.objects.count(), 0)
        self.assertEqual(
            set(response.context['form'].errors.keys()),
            {'title', 'category', 'organizer', 'location', 'event_date', 'capacity', 'description'},
        )

    def test_add_event_rejects_invalid_poster_file(self):
        bad_file = SimpleUploadedFile('poster.txt', b'not an image', content_type='text/plain')
        response = self.client.post(
            reverse('add_event'),
            data={**self.valid_form_data(), 'poster': bad_file},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Event.objects.count(), 0)
        self.assertIn('poster', response.context['form'].errors)
        self.assertContains(response, 'Upload a valid image')


class EventEditTests(EventTestDataMixin, TestCase):
    def test_edit_form_is_prefilled_with_current_information(self):
        event = self.create_event(
            title='Original Title',
            category='Seminar',
            organizer='Original Organizer',
            location='Room 204',
            capacity=60,
        )
        response = self.client.get(reverse('edit_event', args=[event.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['form'].instance.pk, event.pk)
        self.assertContains(response, 'Original Title')
        self.assertContains(response, 'Original Organizer')
        self.assertContains(response, 'Room 204')
        self.assertContains(response, 'value="60"')

    def test_edit_event_updates_database(self):
        event = self.create_event(title='Before Edit', capacity=50)
        data = {
            'title': 'After Edit',
            'category': 'Training',
            'organizer': 'New Organizer',
            'location': 'New Hall',
            'event_date': (timezone.localdate() + timedelta(days=30)).isoformat(),
            'capacity': '75',
            'description': 'Updated description.',
        }
        response = self.client.post(reverse('edit_event', args=[event.pk]), data=data)
        self.assertRedirects(response, reverse('event_detail', args=[event.pk]))
        event.refresh_from_db()
        self.assertEqual(event.title, 'After Edit')
        self.assertEqual(event.category, 'Training')
        self.assertEqual(event.capacity, 75)
        self.assertEqual(event.description, 'Updated description.')

    def test_edit_event_can_replace_poster(self):
        event = self.create_event(title='Poster Edit', poster=make_image('old.png'))
        old_poster = event.poster.name
        response = self.client.post(
            reverse('edit_event', args=[event.pk]),
            data={
                'title': event.title,
                'category': event.category,
                'organizer': event.organizer,
                'location': event.location,
                'event_date': event.event_date.isoformat(),
                'capacity': str(event.capacity),
                'description': event.description,
                'poster': make_image('new.png'),
            },
        )
        self.assertRedirects(response, reverse('event_detail', args=[event.pk]))
        event.refresh_from_db()
        self.assertTrue(event.poster.name.startswith('posters/'))
        self.assertNotEqual(event.poster.name, old_poster)

    def test_edit_event_rejects_zero_capacity(self):
        event = self.create_event(title='Keep Title', capacity=50)
        response = self.client.post(
            reverse('edit_event', args=[event.pk]),
            data={
                'title': 'Changed Title',
                'category': event.category,
                'organizer': event.organizer,
                'location': event.location,
                'event_date': event.event_date.isoformat(),
                'capacity': '0',
                'description': event.description,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('capacity', response.context['form'].errors)
        event.refresh_from_db()
        self.assertEqual(event.title, 'Keep Title')
        self.assertEqual(event.capacity, 50)


class EventDeleteTests(EventTestDataMixin, TestCase):
    def test_delete_confirmation_page_does_not_delete(self):
        event = self.create_event(title='Event To Delete')
        response = self.client.get(reverse('delete_event', args=[event.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Delete this event?')
        self.assertContains(response, 'Event To Delete')
        self.assertContains(response, 'Yes, delete event')
        self.assertContains(response, 'Cancel')
        self.assertTrue(Event.objects.filter(pk=event.pk).exists())

    def test_delete_only_after_post_confirmation(self):
        event = self.create_event(title='Event To Delete')
        response = self.client.post(reverse('delete_event', args=[event.pk]))
        self.assertRedirects(response, reverse('event_list'))
        self.assertFalse(Event.objects.filter(pk=event.pk).exists())

    def test_delete_shows_success_message(self):
        event = self.create_event(title='Event To Delete')
        response = self.client.post(reverse('delete_event', args=[event.pk]), follow=True)
        self.assertContains(response, 'has been deleted')
