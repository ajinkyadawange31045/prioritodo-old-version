# PythonAnywhere Deployment Guide for Cron Integration

## Prerequisites

✓ Your Prioritodo app is already deployed on PythonAnywhere  
✓ You have access to PythonAnywhere account  
✓ Git repository is connected  

---

## Deployment Steps

### 1. Update Code Locally

Make sure these files are in your local repository:

```
todo/views_cron.py          (NEW - cron endpoints)
todo/urls.py                (UPDATED - added cron routes)
prioritodo/settings.py      (UPDATED - added CRON_SECRET_KEY)
cron_setup.py               (NEW - utility script)
CRON_JOB_ORG_SETUP.md       (NEW - full guide)
CRON_QUICKSTART.md          (NEW - quick reference)
```

### 2. Generate Secret Key

```bash
# Option 1: Use utility script
python cron_setup.py generate

# Option 2: Manual generation
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

**Save the key!** You'll need it for both Django settings and cron-job.org

### 3. Update Local Settings

Edit `prioritodo/settings.py`:

```python
CRON_SECRET_KEY = 'your-generated-key-here'
```

### 4. Commit and Push

```bash
git add .
git commit -m "Add cron-job.org integration for reminder scheduling"
git push origin main
```

### 5. Deploy on PythonAnywhere

**Option A: Web UI**
1. Go to PythonAnywhere Dashboard
2. Web app → Reload
3. Select your app and click green "Reload" button
4. Wait 30 seconds for reload to complete ✓

**Option B: SSH (Recommended)**
```bash
# SSH into PythonAnywhere
ssh ajinkyadawange31045@ssh.pythonanywhere.com

# Navigate to project
cd ~/prioritodo

# Pull latest changes
git pull origin main

# Reload web app
touch /var/www/ajinkyadawange31045_pythonanywhere_com_wsgi.py

# Check status
python manage.py runserver 0.0.0.0:8000
```

### 6. Set Environment Variable (Recommended)

In PythonAnywhere Web Console:

```bash
# In Web App settings, add environment variable:
CRON_SECRET_KEY=your-generated-key-here
```

Or hardcode in `settings.py` if preferred:

```python
import os
CRON_SECRET_KEY = os.environ.get('CRON_SECRET_KEY', 'fallback-key')
```

### 7. Test Endpoint

```bash
# Test status endpoint (no auth needed)
curl https://prioritodo.pythonanywhere.com/cron-status/

# Should return:
# {"status": "ok", "service": "prioritodo-cron", ...}

# Test trigger endpoint (needs secret key)
curl -X POST https://prioritodo.pythonanywhere.com/trigger-reminders/your-key-here/

# Should return:
# {"status": "success", "message": "Reminder check completed", ...}
```

---

## PythonAnywhere-Specific Settings

### Enable Logs Directory

The cron logging needs a `logs` directory:

```bash
# SSH into PythonAnywhere
cd ~/prioritodo
mkdir -p logs
chmod 755 logs
```

Update `prioritodo/settings.py`:

```python
import os

# Create logs directory
LOGS_DIR = BASE_DIR / 'logs'
os.makedirs(LOGS_DIR, exist_ok=True)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': str(LOGS_DIR / 'cron.log'),
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['file'],
        'level': 'INFO',
    },
}
```

### Set Correct Permissions

```bash
# From PythonAnywhere console
chmod 777 ~/prioritodo/logs
```

---

## Cron-job.org Setup

### 1. Create Account

1. Go to https://cron-job.org/
2. Click "Sign Up"
3. Use any email (doesn't need to be verified)
4. Confirm email (check spam folder)

### 2. Create Cronjob

1. Dashboard → "Create Cronjob"
2. Fill in details:

| Field | Value |
|-------|-------|
| **Title** | Prioritodo Reminders |
| **URL** | `https://prioritodo.pythonanywhere.com/trigger-reminders/YOUR-SECRET-KEY/` |
| **Request Method** | POST |
| **Schedule** | Every 5 minutes |
| **Enabled** | ✓ YES |
| **Notifications** | Optional (email on failure) |

3. Click "Create" → Done! ✅

### 3. Verify Setup

In cron-job.org dashboard:
1. Find your job: "Prioritodo Reminders"
2. Click "Run Now" button
3. Wait 5 seconds
4. Status should show **200 OK** ✓

---

## Monitoring & Logs

### View Execution History

**In cron-job.org:**
1. Dashboard → Your job name
2. "Execution history" tab
3. Check recent runs (should be 200 OK)

**Expected response:**
```json
{
    "status": "success",
    "message": "Reminder check completed",
    "output": "Checking X tasks with reminders...",
    "timestamp": "2025-12-10T12:30:45.123456Z"
}
```

### Monitor via Logs

On PythonAnywhere:

```bash
# SSH in and watch logs
ssh ajinkyadawange31045@ssh.pythonanywhere.com
tail -f ~/prioritodo/logs/cron.log

# Output should show:
# INFO 2025-12-10 12:30:45 check_reminders ...
```

Or in PythonAnywhere Web Console:

```python
import os
log_file = os.path.expanduser('~/prioritodo/logs/cron.log')
if os.path.exists(log_file):
    with open(log_file, 'r') as f:
        print(f.read()[-1000:])  # Last 1000 chars
```

---

## Troubleshooting

### Status: 401 Unauthorized

**Problem:** Secret key doesn't match

**Fix:**
1. Get your secret key from cron-job.org job URL
2. Verify it matches in `prioritodo/settings.py` CRON_SECRET_KEY
3. Or check environment variable: `echo $CRON_SECRET_KEY`

```bash
# Check what's set on PythonAnywhere
python manage.py shell
from django.conf import settings
print(settings.CRON_SECRET_KEY)
```

### Status: 404 Not Found

**Problem:** URL path is wrong

**Fix:**
1. Verify domain: `prioritodo.pythonanywhere.com` (not pythonanywhere.com)
2. Verify path: `/trigger-reminders/` (not `/api/trigger-reminders/`)
3. Check it's using HTTPS (not HTTP)

### Status: 500 Internal Server Error

**Problem:** Django or database error

**Fix:**
1. Check logs: `tail -f logs/cron.log`
2. Check PythonAnywhere error log:
   ```
   Web → Error log (bottom of page)
   ```
3. Try manually:
   ```bash
   python manage.py check_reminders
   ```

### Database Connection Error

**Problem:** Can't reach database from cron job

**This shouldn't happen** because:
- PythonAnywhere runs within same environment
- Database is local SQLite

**Debug:**
```bash
python manage.py shell
from django.db import connection
print(connection.ensure_connection())  # Should work
```

---

## Performance Optimization

### Rate Limiting

cron-job.org limits to ~200 requests/hour on free tier

With 5-minute interval:
- 5 min × 288 times/day = 4,320 requests/day
- Safe: ✓ (well below limit)

### Database Optimization

For faster notification creation:

```python
# In check_reminders, batch create notifications:
notifications = []
for task in tasks_with_reminders:
    if should_notify(task):
        notifications.append(Notification(...))

Notification.objects.bulk_create(notifications, batch_size=100)
```

---

## Rollback Plan

If cron service is causing issues:

**Option 1: Disable in cron-job.org**
1. Log in to cron-job.org
2. Find job → Toggle OFF
3. Job stops immediately ✓

**Option 2: Change Secret Key**
1. Update `CRON_SECRET_KEY` in settings
2. cron-job.org will get 401 errors (no harm)
3. Disable job in cron-job.org

**Option 3: Delete Endpoint**
1. Remove URL from `todo/urls.py`
2. Push changes
3. Reload PythonAnywhere web app

---

## Upgrading PythonAnywhere

When you upgrade from free to paid tier:

1. **Keep existing setup** (still works!)
2. **Enable native cron** in PythonAnywhere
3. **Disable cron-job.org** to avoid duplicates
4. Or run both if you want redundancy

---

## Verification Checklist

- [ ] Files pushed to GitHub
- [ ] PythonAnywhere web app reloaded
- [ ] Secret key set in settings.py
- [ ] Logs directory created and writable
- [ ] Status endpoint returns 200 OK
- [ ] Trigger endpoint can be called manually
- [ ] cron-job.org account created
- [ ] Cronjob configured in cron-job.org
- [ ] First "Run Now" test successful (200 OK)
- [ ] Notifications created in database
- [ ] Logs written to cron.log

---

## Support Resources

- **Full Guide:** `CRON_JOB_ORG_SETUP.md`
- **Quick Reference:** `CRON_QUICKSTART.md`
- **Setup Utility:** `python cron_setup.py`
- **PythonAnywhere Docs:** https://help.pythonanywhere.com/
- **cron-job.org Help:** https://cron-job.org/en/faq/

---

**Last Updated:** December 10, 2025  
**Tested On:** PythonAnywhere FREE tier  
**Status:** Production Ready ✓
