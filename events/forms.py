from django import forms
from .models import Event


class EventForm(forms.ModelForm):
    """Form used to create and modify events."""

    class Meta:
        model = Event
        fields = [
            'title',
            'category',
            'organizer',
            'location',
            'event_date',
            'capacity',
            'description',
            'poster',
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'e.g. AI and Data Science Student Conference',
            }),
            'category': forms.TextInput(attrs={
                'placeholder': 'e.g. Conference',
            }),
            'organizer': forms.TextInput(attrs={
                'placeholder': 'e.g. Department of Computer Science',
            }),
            'location': forms.TextInput(attrs={
                'placeholder': 'e.g. Main Auditorium, HORIZON Campus',
            }),
            'event_date': forms.DateInput(attrs={'type': 'date'}),
            'capacity': forms.NumberInput(attrs={
                'min': 1,
                'placeholder': 'e.g. 150',
            }),
            'description': forms.Textarea(attrs={
                'rows': 5,
                'placeholder': 'Describe the event, its programme and who it is for.',
            }),
            'poster': forms.ClearableFileInput(attrs={'accept': 'image/*'}),
        }

    def clean_capacity(self):
        capacity = self.cleaned_data.get('capacity')
        if capacity is not None and capacity <= 0:
            raise forms.ValidationError('Capacity must be greater than zero.')
        return capacity
