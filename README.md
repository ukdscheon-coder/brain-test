# ERP Starter App

A minimal beginner-friendly ERP onboarding app for about 10 users.

## Features
- Admin login
- Admin creates user email + temporary password
- User must change password on first login
- Simple user dashboard

## Run
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`

Demo admin account:
- Email: `admin@triple-co.com`
- Password: `Admin123!`

> Change these credentials before production use.
