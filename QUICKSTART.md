# PrioriTodo - Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Prerequisites
- Python 3.9+
- pip

### Installation

```bash
# 1. Navigate to project directory
cd prioritodo

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run migrations
python manage.py migrate

# 4. Create admin account
python manage.py createsuperuser
# Username: admin
# Email: admin@example.com
# Password: admin123

# 5. Start development server
python manage.py runserver
```

### Access the Application

- **Web App**: http://localhost:8000
- **Admin Panel**: http://localhost:8000/admin
- **API**: http://localhost:8000/api/

### Login Credentials
- **Username**: admin
- **Password**: admin123

---

## 📱 Using the App

### Dashboard
1. Open http://localhost:8000
2. You'll see the 4-quadrant Eisenhower Matrix
3. Each quadrant shows tasks organized by priority

### Add a Task
1. Click the **floating action button** (+ icon) at bottom right
2. Choose a quadrant from the menu
3. Fill in the task details:
   - Title (required)
   - Description
   - Tags
   - Due date/time
   - Repeat settings
   - Reminders
4. Click **Save Task**

### Manage Tasks
- **Check off**: Click checkbox to mark complete
- **View details**: Click on quadrant card to expand
- **Edit**: Use admin panel at /admin/

### Quadrants
- **IU** (Red): Important & Urgent - Do First
- **IN** (Green): Important & Not Urgent - Schedule
- **UI** (Yellow): Urgent & Not Important - Delegate
- **NN** (Blue): Not Important Nor Urgent - Eliminate

---

## 🧪 Run Tests

```bash
python manage.py test --verbosity=2
```

**Expected Result**: ✅ 24/24 tests passing

---

## 📊 Import/Export

### Export Tasks to Excel
```bash
python manage.py export_tasks --user admin --output tasks.xlsx
```

### Import Tasks from Excel
```bash
python manage.py import_tasks tasks.xlsx --user admin
```

---

## 🐳 Docker Setup

```bash
# Build and run
docker-compose up --build

# Create superuser
docker-compose exec web python manage.py createsuperuser

# Run tests
docker-compose exec web python manage.py test
```

---

## 📚 API Examples

### Create a Task
```bash
curl -X POST http://localhost:8000/api/tasks/ \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Complete project",
    "quadrant": "IU",
    "description": "Finish the Django project",
    "due_date": "2024-12-31"
  }'
```

### List Tasks
```bash
curl http://localhost:8000/api/tasks/?quadrant=IU
```

### Toggle Task Completion
```bash
curl -X POST http://localhost:8000/api/tasks/<task_id>/toggle_complete/
```

---

## 🎨 Customization

### Change Colors
Edit `todo/templates/todo/base.html` CSS variables:
```css
:root {
    --color-iu: #FDECEC;        /* Important & Urgent */
    --color-in: #DFF6E9;        /* Important & Not Urgent */
    --color-ui: #FFF2D9;        /* Urgent & Not Important */
    --color-nn: #E6EEF0;        /* Not Important Nor Urgent */
}
```

### Add Custom Fields
1. Edit `todo/models.py` - add field to Task model
2. Run: `python manage.py makemigrations`
3. Run: `python manage.py migrate`
4. Update `todo/serializers.py` to include new field
5. Update templates as needed

---

## 🐛 Troubleshooting

### Port Already in Use
```bash
python manage.py runserver 8001
```

### Database Issues
```bash
# Reset database (development only)
rm db.sqlite3
python manage.py migrate
python manage.py createsuperuser
```

### Missing Dependencies
```bash
pip install --upgrade -r requirements.txt
```

### Static Files Not Loading
```bash
python manage.py collectstatic --clear --noinput
```

---

## 📖 Full Documentation

See `README.md` for comprehensive documentation including:
- Detailed installation instructions
- API endpoint reference
- Admin interface guide
- Deployment checklist
- Production setup

---

## 🎯 Next Steps

1. ✅ Create your first task
2. ✅ Organize tasks across quadrants
3. ✅ Add tags for better organization
4. ✅ Set due dates and reminders
5. ✅ Export tasks to Excel
6. ✅ Share with team (admin panel)

---

## 💡 Tips

- Use **IU quadrant** for crisis management
- Use **IN quadrant** for strategic planning
- Use **UI quadrant** for reactive tasks
- Use **NN quadrant** for time wasters
- Review and reorganize tasks weekly
- Archive completed tasks to keep board clean

---

## 🆘 Need Help?

1. Check README.md for detailed documentation
2. Review IMPLEMENTATION_SUMMARY.md for architecture
3. Run tests: `python manage.py test --verbosity=2`
4. Check admin panel: http://localhost:8000/admin/

---

**Happy task managing! 🎉**
