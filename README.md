# HORIZON Events — Event Management System

Django web application built for **HORIZON School of Digital Technologies** (DS Mini-Project).
It lets staff manage academic and extracurricular events: create, list, view, edit and delete
events, and upload posters.

## Features

- **Dashboard (`/`)** — welcome banner, navigation and live statistics (total, upcoming, past events).
- **All Events (`/events/`)** — event cards sorted by date, with poster, category, date, location,
  capacity and a green “Upcoming” / red “Finished” badge.
- **Upcoming Events (`/events/upcoming/`)** — only today's and future events, or the message
  “No upcoming events available”.
- **Event Details (`/events/details/<id>/`)** — full information, full description and poster.
- **Add / Edit Event** — the same `ModelForm` for creating and updating, with validation that
  rejects a capacity of zero or less, and optional poster upload.
- **Delete Event** — confirmation page (title, confirm and cancel buttons); deletion only happens
  on POST.
- **Posters** — uploaded to `media/posters/`; a default HORIZON poster is shown when an event has
  no poster.
- **Admin** — the `Event` model is registered in Django Admin with search and filters.

## Project structure

```
event_project/
├── config/                     # project configuration
│   ├── settings.py             # apps, MySQL database, static and media settings
│   ├── urls.py                 # homepage, admin, events URLs and media serving
│   ├── views.py                # homepage dashboard view
│   ├── static/
│   │   ├── css/style.css       # HORIZON blue / yellow / white theme
│   │   └── images/default_poster.jpg
│   └── templates/
│       ├── base.html           # shared header, navigation, messages and footer
│       ├── home.html
│       └── events/             # card, list, upcoming, detail, form, confirm delete
├── events/                     # the events application
│   ├── models.py               # Event model
│   ├── forms.py                # EventForm (ModelForm)
│   ├── views.py                # list, upcoming, detail, add, edit, delete
│   ├── urls.py
│   ├── admin.py
│   ├── tests.py                # 33 automated tests
│   ├── migrations/
│   └── fixtures/sample_events.json
├── media/posters/              # uploaded posters (4 demo posters included)
├── deliverables/
│   ├── events_db.sql           # SQL export of the MySQL database (deliverable B)
│   └── event_project.zip       # source code archive without .venv (deliverable A)
├── manage.py
└── requirements.txt
```

## Requirements

- Python 3.12+ (developed with Python 3.14)
- MySQL / MariaDB — for example the MySQL module of **XAMPP**
- Python packages listed in `requirements.txt` (`Django`, `mysqlclient`, `pillow`, `tzdata`)

## Setup (XAMPP / phpMyAdmin)

1. Start **Apache** and **MySQL** in the XAMPP Control Panel.
2. Open phpMyAdmin (`http://localhost/phpmyadmin`) and create a database named `events_db`
   (collation `utf8mb4_unicode_ci`), or import `deliverables/events_db.sql` to restore the
   database directly.
3. Create and activate a virtual environment, then install the dependencies:

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

4. Check the database settings in `config/settings.py`. They use the XAMPP defaults:

   ```python
   'NAME': 'events_db',
   'USER': 'root',
   'PASSWORD': '',
   'HOST': '127.0.0.1',
   'PORT': '3306',
   ```

   Change `PASSWORD` if your MySQL root user has one.

5. Apply the migrations:

   ```powershell
   python manage.py makemigrations
   python manage.py migrate
   ```

6. Load the five sample events (optional — skip if you imported `events_db.sql`):

   ```powershell
   python manage.py loaddata sample_events
   ```

7. Create an administrator account (skip if you imported `events_db.sql`):

   ```powershell
   python manage.py createsuperuser
   ```

8. Start the development server:

   ```powershell
   python manage.py runserver
   ```

   Then open `http://127.0.0.1:8000/`.

### Demo administrator account (created for this project)

| Username | Password       |
|----------|----------------|
| `admin`  | `Horizon@2026` |

Admin panel: `http://127.0.0.1:8000/admin/`

## URLs

| Page              | URL                          | View name         |
|-------------------|------------------------------|-------------------|
| Dashboard         | `/`                          | `home`            |
| All Events        | `/events/`                   | `event_list`      |
| Upcoming Events   | `/events/upcoming/`          | `upcoming_events` |
| Add Event         | `/events/add/`               | `add_event`       |
| Event Details     | `/events/details/<id>/`      | `event_detail`    |
| Edit Event        | `/events/edit/<id>/`         | `edit_event`      |
| Delete Event      | `/events/delete/<id>/`       | `delete_event`    |
| Django Admin      | `/admin/`                    | —                 |

## Sample data

Five events are stored in the database and in `events/fixtures/sample_events.json`:

| Event                                      | Date        | Status   | Poster |
|--------------------------------------------|-------------|----------|--------|
| Git and GitHub Training Session            | 2026-10-02  | Finished | default |
| National Coding Challenge                  | 2026-11-14  | Finished | uploaded |
| Cybersecurity Awareness Seminar            | 2026-12-29  | Upcoming | uploaded |
| AI and Data Science Student Conference     | 2027-01-22  | Upcoming | uploaded |
| Django Web Development Workshop            | 2027-02-06  | Upcoming | uploaded |

## Tests

```powershell
python manage.py test events
```

The 33 tests cover the homepage statistics and empty state, URL paths, model validation, list
sorting and status badges, upcoming filtering and empty message, details page, add/edit/delete
flows, invalid capacity rejection, poster upload and replacement, default poster, and admin
registration.
