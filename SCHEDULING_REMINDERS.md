# Scheduling and Reminders

## Auto-Shift Logic
The system runs a daily job to check for tasks that are approaching their deadline.

### Quadrant Escalation
- **Rule**: If a task is in **Quadrant 2 (Important & Not Urgent)** ("IN") and its deadline is within **2 days**, it is automatically moved to **Quadrant 1 (Important & Urgent)** ("IU").
- **Exclusions**:
    - Tasks in "Urgent & Not Important" (UI) or "Not Important & Not Urgent" (NN) are **NOT** shifted.
    - Completed or Archived tasks are ignored.
    - Tasks without due dates are ignored.

### Configuration
The days threshold for escalation can be configured in `settings.py`:
```python
QUADRANT_ESCALATION_DAYS = 2  # Default
```

### Cron Job
The logic is executed via the `auto_shift_tasks` management command, which should be scheduled to run daily.
```bash
python manage.py auto_shift_tasks
```
