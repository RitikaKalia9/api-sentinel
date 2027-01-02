# API Sentinel - Requirements and Design

Ritika Kalia · started 30 Dec 2026

## Introduction

API Sentinel is a web app that tests APIs and shows which ones are failing, and why.

**Problem:** an API can stop working, become slow or return wrong data without anyone noticing. Checking each one by hand takes time.

**Goal:** let a user save endpoints, define what a correct response looks like, run checks and see the results in one place.

**Users:**

- **User:** logs in, manages their own endpoints, runs checks and views results.
- **Admin:** creates user accounts. There is no public sign-up.

## Features and user stories

Detailed acceptance criteria are kept in each Jira item.

| Jira | User story or requirement | Priority |
| --- | --- | --- |
| AS-8 | As a user, I can log in and out. | High |
| AS-9 | As a user, I can add, edit and delete endpoints. | High |
| AS-10 | As a user, I can set the expected status code, maximum response time and required JSON field. | High |
| AS-20 | As a user, I can run a check and see pass or fail. | High |
| AS-11 | As a user, I can see why a check failed. | High |
| AS-12 | The app blocks local and private addresses, including through redirects. | High |
| AS-22 | As a user, I can see an endpoint flagged after 3 failures in a row. | High |
| AS-13 | As a user, I can view run history. | Medium |
| AS-14 | As a user, I can see failing endpoints on a dashboard. | Medium |

## Other requirements

**Security**

- Every page except login requires the user to be logged in.
- Passwords are stored hashed.
- Users can access only their own endpoints and results.
- Only public `http` and `https` addresses are checked. Every redirect is checked too, with at most 5 redirects.
- No passwords or secret keys are stored in the Git repository.
- After 5 wrong passwords for one username from one IP address, login is blocked for 15 minutes. This also covers the admin login page.

**Error handling**

| Case | What the user sees |
| --- | --- |
| Invalid URL | Invalid URL |
| No reply within 10 seconds | Request timed out |
| Server cannot be reached | Could not reach the server |
| Not JSON when a JSON field is required | Response is not valid JSON |
| Local or private address | This address is not allowed |

The app must not crash or show a code error page in any of these cases.

**Technology:** Python, Django, HTML, CSS, JavaScript and a database, chosen at the design stage.

**Data:** only sample data is used.

## Scope and deliverables

**Optional, only if time remains:** scheduled checks (AS-25).

**Not included:**

- Public sign-up
- Request methods other than GET, request headers, request bodies and matching a specific JSON value

**Deliverables:**

- Requirements and design document
- Project board
- Git repository with README
- Code review report (AI and own review)
- Deployed app
- AI usage log
- Test results
- 15-minute demo with a live code change

## Screen layouts

**1. Login**

```
Username  [______________]
Password  [______________]
[ Log in ]
Error message appears here
```

**2. Dashboard**

```
Dashboard | Endpoints | Log out
Total 4   Passing 2   Failing 1   Not checked 1
Flagged 1 (included in Failing)

Failing endpoints
Orders API (Flagged)   Request timed out   10:05
```

**3. Endpoint list**

```
Dashboard | Endpoints | Log out
[ Add endpoint ]
Name        Health   Last checked  Time    Reason             Actions
Users API   Passing  09:50         340 ms  -                  Run Edit Delete History
Orders API  Flagged  10:05         10 s    Request timed out  Run Edit Delete History
```

Each row also shows **Uptime** and **Avg time**, worked out from the endpoint’s last 100 runs. Uptime is the share of runs that passed. Runs with no response count against uptime and are left out of the average.

A **Run all** button checks the endpoints one at a time. JavaScript sends one request per endpoint and waits for the answer before sending the next, so a slow API does not make one long request time out. The page shows progress, then reloads. The page must stay open until it finishes.

**4. Add or edit endpoint**

```
Name                      [______________]
URL                       [______________]
Expected status code      [ 200 ]
Max response time (ms)    [ 2000 ]
Required JSON field       [______________] (optional)
[ Save ]  [ Cancel ]
```

**5. Run history**

```
Orders API
Date and time   Result  Status  Time    Reason
30 Dec, 10:05   Fail    -       10 s    Request timed out
30 Dec, 09:50   Pass    200     340 ms  -
```

Above the table, a **response time chart** (inline SVG) shows the last 100 runs, oldest on the left. Passed runs are green bars. Failed runs are red with a cross, and a run with no response shows only the cross.

## Data model

One user has many endpoints, and one endpoint has many check results.

**User** is Django’s built-in user table. Django stores passwords hashed.

**Endpoint**

| Field | Type | Notes |
| --- | --- | --- |
| id | Number | Primary key |
| owner | Link to User | Who the endpoint belongs to |
| name | Text | Required |
| url | Text | Required |
| expected\_status | Number | Default 200, from 100 to 599 |
| max\_response\_ms | Number | Default 2000, more than 0 |
| required\_field | Text | Optional |
| failure\_count | Number | Failures in a row, default 0 |
| is\_flagged | True or false | True after 3 failures in a row |
| created\_at | Date and time | Set automatically |

**CheckResult**

| Field | Type | Notes |
| --- | --- | --- |
| id | Number | Primary key |
| endpoint | Link to Endpoint | Deleted when the endpoint is deleted |
| checked\_at | Date and time | Set automatically |
| passed | True or false | Result of the check |
| status\_code | Number | Empty if there was no response |
| response\_ms | Number | Empty if there was no response |
| failure\_reason | Text | Empty if the check passed |

**Health** is not stored. It is worked out in this order: Flagged if is\_flagged is true, Not checked if there are no results, otherwise Passing or Failing from the latest result.

**LoginAttempt** stores failed logins: username, IP address, number of failures and time of the last one. There is one row for each username and IP address. A successful login deletes it.

## Architecture

```mermaid
flowchart LR
    B["Browser<br/>HTML, CSS, JavaScript"] --> P["Django<br/>pages, login, forms, dashboard"]
    P -->|run check| S["Address safety check<br/>blocks private addresses"]
    S -->|if allowed| C["Check runner<br/>sends GET, judges result"]
    C --> A["External API<br/>public address only"]
    C --> D[("Database<br/>SQLite / PostgreSQL")]
    P --> D
```

The check runner saves each result in the database, and the pages show it in the browser. Each redirect goes through the address safety check again, and a blocked address is saved as a failed check. The app uses SQLite on the local computer and PostgreSQL when deployed.
