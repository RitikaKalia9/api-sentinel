# API Sentinel - Requirements and Design

Ritika Kalia. Requirements and first design written 29-30 December 2026, before
coding. Checked against the code on 2 January 2027.

**Added later** marks anything decided after the first version of the code
(30 December 2026).

## 1. Introduction

API Sentinel is a web app that tests APIs and shows which ones are failing, and why.

- **Problem:** an API can stop working, become slow or return wrong data without
  anyone noticing. Checking each one by hand takes time.
- **Goal:** save endpoints, say what a correct answer looks like, run checks and
  see the results in one place.
- **User:** logs in, manages their own endpoints, runs checks and views results.
- **Admin:** creates user accounts in `/admin/`. There is no public sign-up.

## 2. User stories and acceptance criteria

The numbers (AS-8 and so on) are Jira items.

### AS-8 Log in and out (High)
As a user, I can log in and out.
1. A correct username and password opens the dashboard (or the page I asked for).
2. A wrong username or password shows "Invalid username or password".
3. Empty fields are not accepted.
4. Without login, every other page of the app sends me to the login page.
5. I can log out, and pages then ask for login again.
6. Passwords are stored hashed, never as plain text.

Related tests: `test_views.py`

### AS-9 Manage endpoints (High)
As a user, I can add, edit and delete endpoints.
1. I can add an endpoint with a name and a URL. Both are required.
2. An invalid URL, or one that is not `http` or `https`, shows "Invalid URL".
3. The list shows each endpoint's health, last check time, response time and
   failure reason.
4. I can edit an endpoint and save the changes.
5. The app asks for confirmation before deleting.
6. I cannot see, edit or delete another user's endpoints (the app says "Not found").

Related tests: `test_views.py`

### AS-10 Set the expected result (High)
As a user, I can say what a correct answer looks like.
1. I can set the expected status code (default 200, from 100 to 599).
2. I can set the maximum response time in milliseconds (default 2000, above 0,
   and up to 10000 in the form; the upper limit was added later). An older,
   larger value is kept until the endpoint is edited.
3. I can set a required JSON field (optional). It must be at the top level.
4. Saved values are shown again when I edit the endpoint.

Related tests: `test_views.py`, `test_checker.py`

### AS-20 Run a check (High)
As a user, I can run a check and see pass or fail.
1. I can click Run on my own endpoint. The app sends a GET request to the URL.
2. It passes only if the status code matches, the time is within the limit and
   the required field (if set) is there.
3. The result shows pass or fail, and is saved with status code, response time
   and date and time.
4. Connecting and reading, including redirects, have a limit of 10 seconds in total.
5. If the expected status is 301, 302, 303, 307 or 308, the first reply with
   that code is judged and not followed (added later).

Related tests: `test_checker.py`

### AS-11 See why a check failed (High)
As a user, I can see why a check failed. The reason is saved in run history.

| When | Message |
|---|---|
| Wrong status code | Expected status 200, got 500 |
| Too slow | Too slow: limit 2000 ms, took 2500 ms |
| Field missing | Missing field: id |
| JSON is not an object, but a field is required (added later) | JSON response must be an object |
| Not JSON, but a field is required | Response is not valid JSON |
| Over 1,000,000 bytes, and a field is required (added later) | Response is too large |
| Bad URL | Invalid URL |
| No answer in time | Request timed out |
| Reply ends before its `Content-Length` (added later) | Response is incomplete |
| Compressed reply, and a field is required (added later) | Unsupported content encoding: gzip |
| Server cannot be reached | Could not reach the server |
| More than 5 redirects | Too many redirects |
| Local or private address | This address is not allowed |

In these cases the app shows the message, not a code error page.

Related tests: `test_checker.py`, `test_safety.py`

### AS-12 Block local and private addresses (High)
1. Only `http` and `https` URLs are allowed, without a username in the address.
2. localhost, private, link-local and other non-public addresses are blocked,
   both IPv4 and IPv6.
3. The app checks the IP addresses behind a domain name. All must be public.
4. Every redirect is checked the same way, and at most 5 are followed.
5. The app connects only to the IP address it has checked.
6. A blocked check shows "This address is not allowed", and no request is sent
   to that address.

Related tests: `test_safety.py`, `test_checker.py`

### AS-22 Flag repeated failures (High)
1. The app counts failures in a row for each endpoint.
2. After 3 in a row the endpoint is shown as Flagged. 1 or 2 do not flag it.
3. A pass sets the count to 0 and removes the flag.
4. Changing anything except the name also resets the count and flag.

Related tests: `test_checker.py`

### AS-13 Run history (Medium)
1. I can see the newest 100 checks of each of my endpoints, newest first.
2. Each row shows date and time, result, status code, time and reason.
3. History stays after logout.
4. I cannot see another user's history.
5. Deleting an endpoint also deletes its history.

Related tests: `test_views.py`

### AS-14 Dashboard (Medium)
1. It shows the total, passing, failing, flagged and not checked counts.
2. A flagged endpoint also counts as failing.
3. It lists failing endpoints, flagged first, with reason and check time.
4. If nothing is failing, it says "Nothing is failing."
5. I see only my own data.

Related tests: `test_views.py`

### Added later (2 January 2027)
These criteria were written after the code, from what it does.

#### AS-27 Uptime and average time
1. The list shows uptime % (1 decimal) and average response time for each
   endpoint, from its newest 100 runs.
2. Uptime is the share of runs that passed.
3. Runs with no response count against uptime and are left out of the average.
4. With no runs, both show "-".

Related tests: `test_stats.py`

#### AS-28 Response time chart
1. The history page draws the newest 100 runs as inline SVG, oldest on the left.
2. Passed runs are green. Failed runs are red with a cross.
3. A run with no response shows only the cross.
4. Pointing at a bar shows its time, duration and result.

Related tests: `test_chart.py`

#### AS-29 Run all
1. Run all checks my endpoints one request at a time and shows progress.
2. One failed request does not stop the others.
3. When all are done the page reloads. If a request could not run, the page
   asks me to reload it.
4. It needs JavaScript, and the page must stay open until it finishes.
5. An endpoint deleted during its check is counted as deleted. The normal Run
   button shows a message on the endpoint list. No result is saved.

Related tests: `test_run_all.py` (server side; the JavaScript has no automated test)

#### AS-30 Limit failed logins
1. After 5 wrong passwords for one username from one IP address, login is
   refused for 15 minutes, even with the right password.
2. After 20 wrong passwords from one IP address, over all usernames, every login
   from that address is refused. The count includes usernames that failed in the
   last 15 minutes.
3. Capital letters in the username do not give extra tries.
4. A successful login clears that username's count. A count also starts again
   after 15 minutes without a failure.
5. The limits cover `/login/` and `/admin/`.

Related tests: `test_lockout.py`

### Other requirements
- **Security:** no passwords or secret keys in the Git repository.
- **Data:** only sample data is used.
- **Added later:** it must run on a host with PostgreSQL (AS-26), and the tests
  run on every push (AS-31).

### Not included
Public sign-up; request methods other than GET; request headers and bodies;
matching a JSON value; scheduled checks (AS-25, optional, not built).

## 3. Screen layouts

The names and numbers below are sample data. Every page after login has the
menu: **Dashboard | Endpoints | Log out**.

### Login

Address: `/login/`.
```
Log in
Username  [______________]
Password  [______________]
[ Log in ]
```
An error appears in the form: wrong password, or too many failed logins
(added later).

### Dashboard

Address: `/`.
```
Total 4   Passing 2   Failing 1   Flagged 1   Not checked 1

Failing endpoints
Name        Health    Reason              Last checked
Orders API  Flagged   Request timed out   30 Dec, 10:05
```

### Endpoint list

Address: `/endpoints/`. Uptime, Avg time and Run all were added later.
```
[ Add endpoint ] [ Run all ]  Checking 1 of 2...
Name and URL  Health   Last checked   Time    Uptime  Avg time  Reason             Actions
Users API     Passing  30 Dec, 09:50  340 ms  100%    340 ms    -                  Run Edit Delete History
Orders API    Flagged  30 Dec, 10:05  -       40%     575 ms    Request timed out  Run Edit Delete History
```

### Add or edit endpoint

Address: `/endpoints/add/`, `/endpoints/<id>/edit/`.
```
Add endpoint
Name                     [______________]
URL                      [______________]
Expected status code     [ 200 ]
Max response time (ms)   [ 2000 ]
Required JSON field      [______________] (optional)
[ Save ]  Cancel
```

### Delete confirmation

Address: `/endpoints/<id>/delete/`.
```
Delete Orders API?
Its run history will also be deleted.
[ Yes, delete ]  Cancel
```

### Run history

Address: `/endpoints/<id>/history/`. The chart was added later.
```
Run history: Orders API
[ Run check ]
Response time     Green: passed. Red with x: failed. Tallest bar: 900 ms.
   x
   #     #     x
   #     #     #
(oldest on the left, newest on the right)

Date and time          Result  Status  Time    Reason
30 Dec 2026, 10:05:00  Fail    -       -       Request timed out
30 Dec 2026, 09:50:00  Pass    200     340 ms  -
```

### Admin

Address: `/admin/`. Django's built-in pages, used to create users.

## 4. Data model

```mermaid
erDiagram
    USER ||--o{ ENDPOINT : owns
    ENDPOINT ||--o{ CHECKRESULT : has
```

`LoginAttempt` is not linked to `User`: a failed login may use a name that
does not exist.

### User

Django's built-in table (username, hashed password and so on).

### Endpoint

| Field | Type | Rules |
|---|---|---|
| id | Number | Primary key |
| owner | Link to User | Deleted with the user |
| name | Text, up to 100 | Required |
| url | Text, up to 500 | Required |
| expected_status | Number | Default 200, 100 to 599 |
| max_response_ms | Number | Default 2000, at least 1; the form allows up to 10000 |
| required_field | Text, up to 100 | Optional |
| failure_count | Number | Default 0 |
| is_flagged | True/false | Default false |
| created_at | Date and time | Set automatically |

### CheckResult

| Field | Type | Rules |
|---|---|---|
| id | Number | Primary key |
| endpoint | Link to Endpoint | Deleted with the endpoint |
| checked_at | Date and time | Set automatically |
| passed | True/false | |
| status_code | Number | Empty if there was no response |
| response_ms | Number | Empty if there was no response |
| failure_reason | Text, up to 300 | Empty if passed |

### LoginAttempt

Added later.

| Field | Type | Rules |
|---|---|---|
| id | Number | Primary key |
| username | Text, up to 150 | Saved in small letters |
| ip | Text, up to 45 | One row for each username and IP |
| failures | Number | Default 0 |
| last_failure | Date and time | Used for the 15 minute wait |

Django also makes its own tables for sessions, groups, permissions, content
types, the admin log and migrations.

**Health** is not stored. It is worked out: Flagged if `is_flagged`, else Not
checked if there are no results, else Passing or Failing from the latest result.

## 5. Architecture

```mermaid
flowchart TD
    B["Browser: HTML, CSS, JavaScript"] --> G["Gunicorn (on Render)"]
    G --> D["Django: middleware, login, views, templates"]
    D --> L["lockout.py: login limit"]
    D -->|run a check| C["checker.py: sends GET, judges result"]
    C --> S["safety.py: is the address public?"]
    C -->|only if allowed| A["External API"]
    D --> DB[("SQLite locally / PostgreSQL on Render")]
    L --> DB
    C --> DB
```

| File | Job |
|---|---|
| `monitor/views.py` | What each page does |
| `monitor/forms.py` | Checks what the user typed |
| `monitor/models.py` | Tables, health and uptime |
| `monitor/safety.py` | Blocks unsafe addresses |
| `monitor/checker.py` | Sends the request, decides pass or fail |
| `monitor/lockout.py` | Limits failed logins (added later) |
| `monitor/chart.py` | Places the chart bars (added later) |
| `static/app.js` | "Running..." button and Run all |

WhiteNoise serves the CSS and JavaScript. Gunicorn and Render were set up after
the first version of the code (added later).

## 6. Pages and who can open them

| Address | Method | What it does | Who |
|---|---|---|---|
| `/login/` | GET, POST | Log in | Anyone |
| `/logout/` | POST | Log out | Anyone (used when logged in) |
| `/` | GET | Dashboard | Logged in, own data |
| `/endpoints/` | GET | List | Logged in, own data |
| `/endpoints/add/` | GET, POST | Add | Logged in |
| `/endpoints/<id>/edit/` | GET, POST | Edit | Owner only |
| `/endpoints/<id>/delete/` | GET, POST | Confirm, then delete | Owner only |
| `/endpoints/<id>/run/` | POST | Run a check (page, or JSON for Run all) | Owner only |
| `/endpoints/<id>/history/` | GET | Chart and history | Owner only |
| `/admin/` | GET, POST | Manage users | Staff accounts only |
| `/static/...` | GET | CSS and JavaScript | Anyone |

A logged-out visitor is sent to the login page. A different user gets "Not
found". Every form sends a CSRF token.

## 7. Decisions

"Other option" is the alternative to compare with. It does not mean every
option was debated at the time.

| Decision | Other option | Why this one | Trade-off | When |
|---|---|---|---|---|
| Django with server-made pages | Separate JavaScript front end | Login, forms and database come built in; less code | Pages reload | Before coding |
| SQLite locally, PostgreSQL deployed | PostgreSQL in both | Nothing to install locally | The two databases can behave differently | Before coding |
| GET requests only | All methods, headers, bodies | Fits one week | Many APIs cannot be tested | Before coding |
| No public sign-up | Sign-up page | Less to secure | Admin must create users | Before coding |
| Work out health when needed | Store it in the table | It cannot get out of date | Extra database queries | Before coding |
| Flag after 3 failures in a row | Flag on the first failure | One short problem does not raise a flag | A real fault is flagged later | Before coding |
| Connect to the checked IP | Check the name, then let the library connect | The name cannot change to a private address in between | More code; only one address is tried | Before coding |
| Uptime from the last 100 runs | All runs, or last 24 hours | Recent and simple; runs are manual | Not based on time | Added later |
| Chart as inline SVG made by Django | A chart library | No new library, works without JavaScript | Simple chart, little interaction | Added later |
| Run all: one request at a time | One long request, or all at once | A slow API does not time out the whole page | Slower; page must stay open | Added later |
| Login limit in a database table | A new library, or memory | No new library; shared by both server processes and kept after restart | A database write on each failure | Added later |
| Count by username and IP | Username only | Someone elsewhere cannot lock you out | Many IP addresses get more tries | Added later |
| Second limit: 20 failures for each IP | Only the username and IP limit | Stops one address trying many usernames | People sharing a network can block each other | Added later |
| Read the IP from `CF-Connecting-IP` on Render | `X-Forwarded-For` | The visitor can forge the start of `X-Forwarded-For` | Depends on Render; found in community projects, not official docs | Added later |
| Host on Render | Another host, or local only | Runs Django with PostgreSQL on a free plan | App sleeps when idle; free database expires | Added later |
| GitHub Actions on both databases | Test only on my computer | Finds database differences on every push | Does not stop a bad deploy | Added later |
