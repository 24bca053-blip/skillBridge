# SkillBridge — Student Skill Exchange Platform

A Flask + MySQL web application for students to teach skills they know and learn skills they want.

## Features

- Student registration, login and logout
- Profile and department details
- Skill directory and teach/learn preferences
- Complementary skill matching
- Exchange requests with accept/reject workflow
- Private chat for accepted exchanges
- Learning session scheduling
- One review per user per exchange
- Notifications
- Admin dashboard, skill management and account moderation
- Responsive Bootstrap-based interface
- CSRF protection and hashed passwords

## Requirements

- Python 3.10+
- MySQL 8+
- VS Code (recommended)

## 1. Create a MySQL database and user

Open MySQL Workbench or the MySQL command line and run `schema.sql`.
Change the sample password in that file before running it.

## 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
py -m venv .venv
.venv\\Scripts\\Activate.ps1
```

Windows Command Prompt:

```cmd
py -m venv .venv
.venv\\Scripts\\activate.bat
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

## 3. Install dependencies

```bash
pip install -r requirements.txt
```

## 4. Configure environment variables

Copy `.env.example` to `.env` and update `SECRET_KEY` and `DATABASE_URL`.

Example:

```env
SECRET_KEY=use-a-long-random-secret
DATABASE_URL=mysql+pymysql://skillbridge_user:your_password@localhost/skillbridge
FLASK_DEBUG=1
```

If your MySQL password contains special URL characters, URL-encode them.

## 5. Create tables and sample data

```bash
flask --app app init-db
flask --app app seed
```

The seed command creates sample skills and this initial admin account:

- Email: `admin@skillbridge.local`
- Password: `ChangeMe123!`

**Immediately change the admin password before using this project beyond a local demo.**
For a real deployment, set `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `.env` before running the seed command. The current starter does not include a password-change screen.

## 6. Run the website

```bash
flask --app app run --debug
```

Open http://127.0.0.1:5000

## 7. First-use test flow

1. Register two student accounts using different email addresses.
2. In account A, add `Python` as Teach and `UI/UX Design` as Learn.
3. In account B, add `UI/UX Design` as Teach and `Python` as Learn.
4. Open Discover in account A. Account B should appear as a complementary match.
5. Open the profile and send an exchange request.
6. Log into account B and accept the request on Dashboard.
7. Both accounts can now use Chat and schedule sessions.

## Project structure

```text
skillbridge/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── schema.sql
├── README.md
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── auth.html
│   ├── dashboard.html
│   ├── profile.html
│   ├── skills.html
│   ├── my_skills.html
│   ├── discover.html
│   ├── user_detail.html
│   ├── new_request.html
│   ├── chat.html
│   ├── sessions.html
│   ├── review.html
│   ├── notifications.html
│   ├── admin.html
│   └── error.html
└── static/
    ├── css/style.css
    └── js/app.js
```

## Database tables

- `users`
- `skills`
- `user_skills`
- `exchange_requests`
- `messages`
- `learning_sessions`
- `reviews`
- `notifications`

The SQLAlchemy models in `app.py` are the source of truth for table definitions. `schema.sql` creates the database and database user; `flask init-db` creates the application tables.

## Important implementation notes

- Passwords are hashed using Werkzeug; plaintext passwords are not stored.
- Flask-WTF CSRF protection is enabled on forms.
- Chat is only available to the two participants in an accepted exchange.
- The match score is a simple demonstrator score based on complementary skill count. It is not an AI prediction.
- This is a local-development starter. Before public deployment, add email verification, password reset, rate limiting, secure HTTPS cookies, stronger admin credential management, moderation/report workflows, automated tests, database migrations, and production logging.
- The session meeting note is visible to both exchange participants. Do not place private credentials or sensitive personal data in it.
- Bootstrap and Google Fonts are loaded from CDNs, so those visual assets need an internet connection.
