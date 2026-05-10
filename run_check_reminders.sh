#!/bin/bash
cd /home/prioritodo/prioritodo
source /home/prioritodo/.virtualenvs/my-django-venv/bin/activate
python manage.py check_reminders
