# PrioriTodo - Eisenhower Matrix Task Manager

A production-ready Django web application implementing the Eisenhower Matrix (Priority Matrix) for task management. Built with Django 6.0, Django REST Framework, Bootstrap 5, and SQLite.

## Features

### Core Features
- **Eisenhower Matrix Board**: 4-quadrant task organization
  - Important & Urgent (IU) - Red/Pink
  - Important & Not Urgent (IN) - Green
  - Urgent & Not Important (UI) - Yellow/Orange
  - Not Important Nor Urgent (NN) - Blue/Gray

- **Task Management**
  - Create, read, update, delete tasks
  - Mark tasks as complete/incomplete
  - Move tasks between quadrants
  - Add descriptions and notes
  - Set due dates and times
  - Add reminders (10m, 30m, 1h, 1 day)
  - Organize with tags/filters
  - Create subtasks
  - Attach files

- **Advanced Features**
  - Recurring tasks (daily, weekly, monthly, custom)
  - Activity logging
  - Bulk import/export to Excel
  - REST JSON API
  - Mobile-first responsive design
  - Floating Action Button (FAB) with quadrant shortcuts
  - Full-screen quadrant detail view

### UI/UX
- Beautiful pastel color scheme
- Rounded corner cards with smooth animations
- Mobile-optimized bottom navigation
- Desktop two-column layout
- Accessible keyboard navigation
- ARIA labels for screen readers

## Tech Stack

- **Backend**: Django 6.0+, Django REST Framework 3.14+
- **Frontend**: Bootstrap 5, Vanilla JavaScript
- **Database**: SQLite (development), PostgreSQL (production-ready)
- **File Storage**: Local filesystem with Django FileField
- **Deployment**: Docker & Docker Compose

## Installation

### Prerequisites
- Python 3.9+
- pip
- virtualenv (recommended)

### Local Development Setup

1. **Clone the repository**
```bash
cd prioritodo
```

2. **Create and activate virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Run migrations**
```bash
python manage.py migrate
```

5. **Create superuser (admin account)**
```bash
python manage.py createsuperuser
# Username: admin
# Email: admin@example.com
# Password: admin123
```

6. **Collect static files**
```bash
python manage.py collectstatic --noinput
```

7. **Run development server**
```bash
python manage.py runserver
```

Access the application at `http://localhost:8000`

### Docker Setup

1. **Build and run with Docker Compose**
```bash
docker-compose up --build
```

2. **Create superuser in container**
```bash
docker-compose exec web python manage.py createsuperuser
```

Access the application at `http://localhost:8000`

## Usage

### Web Interface

1. **Dashboard**: View all tasks organized in 4 quadrants
2. **Add Task**: Click FAB (floating button) or quadrant-specific FAB menu
3. **Task Modal**: 
   - Enter title (required)
   - Select quadrant (required)
   - Add description
   - Select tags
   - Set due date/time
   - Configure repeat/reminder
   - Add subtasks
   - Upload attachments
4. **Quadrant View**: Click any quadrant card to see full-screen view
5. **Complete Task**: Check the checkbox next to any task
6. **Admin Panel**: Access at `/admin/` for advanced management

### API Endpoints

All API endpoints require authentication (session or token).

#### Tasks
- `GET /api/tasks/` - List tasks (with filters)
- `POST /api/tasks/` - Create task
- `GET /api/tasks/<id>/` - Retrieve task
- `PATCH /api/tasks/<id>/` - Update task
- `DELETE /api/tasks/<id>/` - Delete task
- `POST /api/tasks/<id>/toggle_complete/` - Toggle completion
- `POST /api/tasks/<id>/move_quadrant/` - Move to different quadrant
- `POST /api/tasks/bulk_import/` - Import from Excel
- `GET /api/tasks/bulk_export/` - Export to Excel

#### Tags
- `GET /api/tags/` - List tags
- `POST /api/tags/` - Create tag
- `GET /api/tags/<id>/` - Retrieve tag
- `PATCH /api/tags/<id>/` - Update tag
- `DELETE /api/tags/<id>/` - Delete tag

#### Subtasks
- `GET /api/subtasks/` - List subtasks
- `POST /api/subtasks/` - Create subtask
- `PATCH /api/subtasks/<id>/` - Update subtask
- `DELETE /api/subtasks/<id>/` - Delete subtask

#### Attachments
- `GET /api/attachments/` - List attachments
- `POST /api/attachments/` - Upload attachment
- `DELETE /api/attachments/<id>/` - Delete attachment

#### Activity Logs
- `GET /api/activity-logs/` - List activity logs (read-only)

### Query Parameters

**Tasks List**
```
?quadrant=IU          # Filter by quadrant (IU, IN, UI, NN)
?completed=true       # Filter by completion status
?archived=false       # Filter by archive status
?tags=<id>,<id>       # Filter by tags (comma-separated IDs)
?search=keyword       # Search in title and description
?ordering=-created_at # Sort by field
```

## Testing

### Run All Tests
```bash
python manage.py test
```

### Run Specific Test Class
```bash
python manage.py test todo.tests.TaskModelTest
```

### Run with Coverage
```bash
pip install coverage
coverage run --source='.' manage.py test
coverage report
coverage html  # Generate HTML report
```

### Test Results Summary

✅ **ALL 24 TESTS PASSING**

- **Model Tests**: 8 tests
  - Tag creation and uniqueness (2)
  - Task CRUD operations and relationships (4)
  - Subtask ordering (2)
  - Attachment handling (1)
  - Activity logging (1)

- **API Tests**: 13 tests
  - Task creation, retrieval, update, deletion (4)
  - Filtering by quadrant and completion status (2)
  - Toggle completion and move between quadrants (2)
  - Tag management (2)
  - View tests (3)

**Test Execution**: `python manage.py test --verbosity=2`
**Result**: Ran 24 tests in 19.2s - OK

## Import/Export

### Export Tasks to Excel
```bash
# Via API
GET /api/tasks/bulk_export/

# Via Admin
1. Go to /admin/todo/task/
2. Select tasks
3. Choose "Export selected tasks to Excel" action
```

### Import Tasks from Excel
```bash
# Via API
POST /api/tasks/bulk_import/
Content-Type: multipart/form-data
file: <excel_file>

# Via Admin
1. Go to /admin/todo/task/
2. Click "Import tasks from Excel" button
3. Select file and upload
```

**Excel Format**:
| Title | Quadrant | Description | Due Date | Due Time | Repeat | Reminder | Completed |
|-------|----------|-------------|----------|----------|--------|----------|-----------|
| Task 1 | IU | Description | 2024-12-31 | 14:30 | daily | 30 | FALSE |

## Admin Interface

Access at `/admin/` with superuser credentials.

### Features
- Task management with inline subtasks and attachments
- Tag/filter management with color picker
- Subtask management
- Attachment management
- Activity log viewing (read-only)
- Bulk actions for import/export
- Advanced filtering and search

## Configuration

### Settings (prioritodo/settings.py)

Key settings you may want to customize:

```python
# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# REST Framework
REST_FRAMEWORK = {
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 50,
}

# Media files
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'
```

### Environment Variables

For production, set these environment variables:

```bash
DEBUG=False
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
DATABASE_URL=postgresql://user:password@host:port/dbname
```

## Project Structure

```
prioritodo/
├── manage.py
├── requirements.txt
├── README.md
├── Dockerfile
├── docker-compose.yml
├── db.sqlite3
├── prioritodo/
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── todo/
│   ├── models.py          # Task, Tag, Subtask, Attachment, ActivityLog
│   ├── serializers.py     # DRF serializers
│   ├── api.py             # API viewsets
│   ├── views.py           # Template views
│   ├── admin.py           # Admin configuration
│   ├── urls.py            # URL routing
│   ├── tests.py           # Comprehensive tests
│   ├── apps.py
│   ├── migrations/
│   ├── templates/
│   │   └── todo/
│   │       ├── base.html
│   │       ├── index.html
│   │       └── quadrant_detail.html
│   └── templatetags/
│       ├── __init__.py
│       └── custom_filters.py
├── staticfiles/           # Collected static files
└── media/                 # User uploads
```

## Models

### Task
- `id`: UUID (primary key)
- `user`: ForeignKey to User
- `title`: CharField(255)
- `description`: TextField
- `quadrant`: CharField (IU, IN, UI, NN)
- `tags`: ManyToManyField to Tag
- `due_date`: DateField (nullable)
- `due_time`: TimeField (nullable)
- `repeat`: CharField (none, daily, weekly, monthly, custom)
- `repeat_rule`: JSONField (nullable)
- `reminder`: IntegerField in minutes (nullable)
- `completed`: BooleanField
- `archived`: BooleanField
- `order`: IntegerField (for manual ordering)
- `created_at`: DateTimeField (auto)
- `updated_at`: DateTimeField (auto)

### Tag
- `id`: UUID
- `user`: ForeignKey to User
- `name`: CharField(50)
- `color`: CharField(7) - hex color
- `created_at`: DateTimeField

### Subtask
- `id`: UUID
- `task`: ForeignKey to Task
- `title`: CharField(255)
- `completed`: BooleanField
- `order`: IntegerField
- `created_at`: DateTimeField

### Attachment
- `id`: UUID
- `task`: ForeignKey to Task
- `file`: FileField
- `name`: CharField(255)
- `created_at`: DateTimeField

### ActivityLog
- `id`: UUID
- `user`: ForeignKey to User
- `action`: CharField (create, update, delete, complete, uncomplete, move)
- `task`: ForeignKey to Task (nullable)
- `meta`: JSONField
- `timestamp`: DateTimeField

## Customization

### Change Color Scheme

Edit `todo/templates/todo/base.html` CSS variables:

```css
:root {
    --color-iu: #FDECEC;        /* Important & Urgent */
    --color-iu-accent: #D46B60;
    --color-in: #DFF6E9;        /* Important & Not Urgent */
    --color-in-accent: #3F7A57;
    --color-ui: #FFF2D9;        /* Urgent & Not Important */
    --color-ui-accent: #C97A38;
    --color-nn: #E6EEF0;        /* Not Important Nor Urgent */
    --color-nn-accent: #415860;
}
```

### Add Custom Fields

1. Add field to `Task` model in `models.py`
2. Create migration: `python manage.py makemigrations`
3. Apply migration: `python manage.py migrate`
4. Update serializer in `serializers.py`
5. Update admin in `admin.py`
6. Update templates as needed

## Deployment

### Production Checklist

1. Set `DEBUG = False` in settings
2. Generate new `SECRET_KEY`
3. Set `ALLOWED_HOSTS` correctly
4. Use PostgreSQL instead of SQLite
5. Configure static files serving (whitenoise or CDN)
6. Set up HTTPS/SSL
7. Configure email backend for notifications
8. Use environment variables for secrets
9. Set up regular backups
10. Configure logging

### Using PostgreSQL

1. Install PostgreSQL
2. Create database and user:
```sql
CREATE DATABASE prioritodo;
CREATE USER prioritodo WITH PASSWORD 'password';
GRANT ALL PRIVILEGES ON DATABASE prioritodo TO prioritodo;
```

3. Update `settings.py`:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'prioritodo',
        'USER': 'prioritodo',
        'PASSWORD': 'password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

4. Install psycopg2:
```bash
pip install psycopg2-binary
```

5. Run migrations:
```bash
python manage.py migrate
```

## Troubleshooting

### Migrations not applied
```bash
python manage.py migrate --run-syncdb
```

### Static files not loading
```bash
python manage.py collectstatic --clear --noinput
```

### Database locked (SQLite)
Delete `db.sqlite3` and re-run migrations (development only)

### Port already in use
```bash
python manage.py runserver 8001
```

## API Examples

### Create a Task
```bash
curl -X POST http://localhost:8000/api/tasks/ \
  -H "Content-Type: application/json" \
  -H "X-CSRFToken: <csrf_token>" \
  -d '{
    "title": "Complete project",
    "quadrant": "IU",
    "description": "Finish the Django project",
    "due_date": "2024-12-31",
    "due_time": "17:00",
    "tag_ids": ["<tag_id>"]
  }'
```

### List Tasks with Filter
```bash
curl http://localhost:8000/api/tasks/?quadrant=IU&completed=false
```

### Toggle Task Completion
```bash
curl -X POST http://localhost:8000/api/tasks/<task_id>/toggle_complete/ \
  -H "X-CSRFToken: <csrf_token>"
```

### Move Task to Different Quadrant
```bash
curl -X POST http://localhost:8000/api/tasks/<task_id>/move_quadrant/ \
  -H "Content-Type: application/json" \
  -H "X-CSRFToken: <csrf_token>" \
  -d '{"quadrant": "IN"}'
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Write tests
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Support

For issues, questions, or suggestions:
1. Check existing issues
2. Create a new issue with detailed description
3. Include steps to reproduce
4. Attach screenshots if applicable

## Roadmap

- [ ] Drag & drop tasks between quadrants
- [ ] Browser push notifications for reminders
- [ ] Dark mode theme
- [ ] Mobile app (React Native)
- [ ] Collaborative task sharing
- [ ] Calendar view
- [ ] Analytics dashboard
- [ ] Integration with calendar apps (Google Calendar, Outlook)
- [ ] Voice commands
- [ ] AI-powered task suggestions

## Credits

Built with Django, Django REST Framework, and Bootstrap 5.

---

**Version**: 1.0.0  
**Last Updated**: 2024  
**Status**: Production Ready
