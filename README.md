# API Sentinel

A Django web app that checks API endpoints and shows which ones fail, and why.

## Features
- Login and logout (the admin creates accounts)
- Login is blocked for up to 15 minutes after 5 wrong passwords for one username
  from one IP address, or 20 from one IP address over all usernames (also on
  `/admin/`)
- Add, edit and delete endpoints
- With a required field, the JSON response must be an object such as
  `{"id": 1}`, not a list or a single value
- Expected status code, maximum response time (up to 10000 ms, because a check
  stops after 10 seconds) and required JSON field. A
  required field can only be checked in a response of up to 1,000,000 bytes.
- Run a check, see pass or fail with the reason, and view run history
- Response time chart of the last 100 runs (inline SVG). Failed runs are red
  with a cross, also when there was no response.
- **Run all** checks your endpoints one request at a time (needs JavaScript).
  Keep the page open until it finishes.
- If an endpoint is deleted while it is being checked, no result is saved and
  the app says so.
- An endpoint is flagged after 3 failures in a row
- Dashboard
- Uptime % and average response time for each endpoint, from its last 100 runs.
  Uptime is the share of runs that passed. Runs with no response count against
  uptime and are left out of the average.
- Blocks local and private addresses, including through redirects
- A response that ends before its `Content-Length` fails as incomplete
- Compressed responses are not unpacked. With a required field they fail as
  an unsupported content encoding
- Redirects are followed (up to 5). If the expected status is a redirect code
  (301, 302, 303, 307, 308), a reply with that code is judged and not followed.

## Documents
- [Requirements and design](docs/DESIGN.md)
- [Code review report](docs/CODE_REVIEW.md)
- [AI usage log](docs/AI_USAGE_LOG.md)
- [Test results](docs/test_results.txt)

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

GitHub Actions (`.github/workflows/tests.yml`) also runs the tests on every
push, once with SQLite and once with PostgreSQL. See the **Actions** tab.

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
- Checks run only when you click Run or Run all
- Only the newest 100 results are shown

## Deploy on Render with PostgreSQL

1. **Database:** New > Postgres, Free plan. Copy its **Internal Database URL**.
2. **Web app:** New > Web Service, pick this repository and the `main` branch.
   Use the **same region** as the database.
3. **Build Command**

       pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate && (python manage.py createsuperuser --noinput || true)

4. **Start Command** (settings come from `gunicorn.conf.py`)

       gunicorn sentinel.wsgi

5. **Environment variables.** Enter them in Render only, never in Git.

   | Key | Value |
   |---|---|
   | `DJANGO_SECRET_KEY` | Use Render's **Generate** button |
   | `DJANGO_ALLOWED_HOSTS` | Your host name without `https://`, such as `your-app.onrender.com` |
   | `DATABASE_URL` | The Internal Database URL |
   | `CLIENT_IP_HEADER` | `HTTP_CF_CONNECTING_IP` (the visitor's address, for the login limit) |
   | `DJANGO_SUPERUSER_USERNAME` | Your login name |
   | `DJANGO_SUPERUSER_PASSWORD` | A long, new password |
   | `DJANGO_SUPERUSER_EMAIL` | Your email |

   Do not set `DJANGO_DEBUG`.

6. Create the service, wait for **Live**, then log in.

**About the login:** `createsuperuser` creates it on the first build. On later
builds the user already exists, and `|| true` lets the build continue. This also
hides other errors from that one command, so if you cannot log in, read the build
log. Changing `DJANGO_SUPERUSER_PASSWORD` later does **not** change the password;
use `/admin/`.

**Free plan limits:** the app sleeps when idle and takes about a minute to wake,
and a free database expires 30 days after it is created.
