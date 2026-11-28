# Smart Internship Management System — DTI412 Lab 05

Django authentication, a custom user model, role-based access control (RBAC) and `.env` secret protection.

**Stack:** Python 3.10+, Django 5.2, python-dotenv, SQLite

## Setup

```bash
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env           # macOS/Linux: cp .env.example .env  — then set SECRET_KEY
python manage.py migrate         # also creates the Student / Lecturer / Admin groups
python manage.py createsuperuser
python manage.py seed_demo       # optional: demo users + sample requests (password Demo@12345)
python manage.py runserver
```

## Roles

| Role | Group | Can do |
|---|---|---|
| Student | `Student` | Register, view profile, submit and track their own internship requests |
| Lecturer | `Lecturer` | Open `/lecturer/` and approve or reject requests from students in their own faculty |
| Admin / Staff | `Admin` or superuser | See user statistics on the dashboard and manage users, groups and requests in `/admin/` |

Users who aren't in an allowed group get a **403 Forbidden** page. Anonymous users are sent to the login page.

## URLs

| URL | Purpose |
|---|---|
| `/login/`, `/logout/` (POST) | Session authentication |
| `/register/` | Challenge B: self-registration (with student_id and faculty) |
| `/dashboard/` | Challenge C: the dashboard shows different widgets for each role |
| `/profile/` | Challenge A: profile page (requires login) |
| `/lecturer/` | Part 5: lecturer dashboard (protected by RBAC) |
| `/requests/`, `/requests/new/` | Challenge D: student requests |
| `/requests/review/` | Challenge D: lecturer review queue |
| `/admin/` | Django admin (CustomUser, Groups, InternshipRequest) |

## Tests

```bash
python manage.py test
```

There are 23 tests. They cover the custom user model, login and logout, the 403 RBAC response, and each of Challenges A–D.

## Lab parts and where they live

- **Part 1–2:** `venv/` (git-ignored), `requirements.txt`, `config/`
- **Part 3:** `accounts/models.py` (`CustomUser`), `AUTH_USER_MODEL` in `config/settings.py`
- **Part 4:** `accounts/views.py` (`user_login`, `user_logout`, `dashboard`), `accounts/urls.py`
- **Part 5:** `accounts/migrations/0002_create_role_groups.py`, `lecturer_dashboard`, `accounts/decorators.py`
- **Part 6:** `.env` (git-ignored), `.env.example`, and `load_dotenv()` in `config/settings.py`
- **Part 7:** `.gitignore`
- **Challenge D:** the `internships/` app (`InternshipRequest` model, views, admin)
