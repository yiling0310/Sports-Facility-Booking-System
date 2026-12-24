# Sports Facility Booking System

Django and MySQL project for a University Sports Facility Booking System.

## Local setup

1. Activate the project virtual environment.
2. Install dependencies: `pip install -r requirements.txt`.
3. Create the MySQL database and application user.
4. Copy `.env.example` to `.env`; set a unique `SECRET_KEY` and database credentials.
5. Run `python manage.py migrate`.
6. Seed roles once:

   ```python
   from apps.accounts.models import Role
   for name in ("Student", "Staff", "Admin"):
       Role.objects.get_or_create(role_name=name)
   ```

7. Start with `python manage.py runserver`.

## Member 3 routes

- `/` redirects to login.
- `/accounts/register/` public Student registration only.
- `/accounts/login/`, `/accounts/logout/`, `/accounts/dashboard/`.
- `/accounts/password-reset/` password reset flow (console email backend in local development).
- `/admin-portal/` Admin dashboard.
- `/admin-portal/users/` search and filter users.
- `/admin-portal/users/create/` Admin-only account creation for Student, Staff or Admin.
- `/admin-portal/users/<id>/edit/` Admin-only user updates.

## Security

- Passwords use Django's password hashing and configured validators.
- Public registration cannot select Staff or Admin roles.
- Admin Portal views require the Admin role.
- Admin cannot remove their own Admin access or deactivate themselves.
- The last active Admin cannot be deactivated or demoted.
- Logout is POST-only and CSRF-protected.
- Important account actions are written to Audit Logs.
- Local secrets belong in `.env`; never commit `.env`, `.venv`, or credentials.
- For production, use HTTPS, `DEBUG=False`, secure cookie settings, a real email backend, and least-privilege database credentials.

## Team boundaries

Member 1 owns Student and Sports/Facilities. Member 2 owns Staff and Audit Logs model. Member 3 owns project configuration, Accounts, authentication/RBAC, and Admin Portal. Booking workflows are shared by Members 1 and 2.
