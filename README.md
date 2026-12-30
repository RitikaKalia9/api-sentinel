# API Sentinel

A Django web app that checks API endpoints and shows which ones fail, and why.

## Features
- Login and logout (the admin creates accounts)
- Add, edit and delete endpoints
- Expected status code, maximum response time and required JSON field
- Run a check, see pass or fail with the reason, and view run history
- An endpoint is flagged after 3 failures in a row
- Dashboard
- Blocks local and private addresses, including through redirects

## Run it on Windows (PowerShell)
Open PowerShell inside this folder (the one with `manage.py`).

    python -m venv venv
    venv\Scripts\python -m pip install -r requirements.txt
    copy .env.example .env
    venv\Scripts\python manage.py migrate
    venv\Scripts\python manage.py createsuperuser
    venv\Scripts\python manage.py runserver

Open http://127.0.0.1:8000. To add more users, use http://127.0.0.1:8000/admin.

## Run the tests

    venv\Scripts\python manage.py test

## Sample data to try

| URL | Settings | Expected result |
|---|---|---|
| https://jsonplaceholder.typicode.com/users/1 | field `id` | Pass |
| https://jsonplaceholder.typicode.com/users/1 | field `age` | Missing field |
| https://httpbin.org/status/500 | status 200 | Wrong status |
| https://httpbin.org/delay/12 | any | Request timed out |
| http://127.0.0.1:8000 | any | This address is not allowed |

These are public test services and can sometimes be slow or down.

## Limitations
- GET requests only; no custom headers or request body
- The required JSON field must be at the top level
- Checks run only when you click Run
- Only the newest 100 results are shown

## Deployment
Set `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS` and `DATABASE_URL` on the host.
Build: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`
Start: `gunicorn sentinel.wsgi`
