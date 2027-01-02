# Code review report

## 1. My own review

| Seriousness | What is wrong | How I found it | What I did |
|---|---|---|---|
| | | | |

## 2. AI review

Reviewer: Claude, 2 January 2027. Findings were made on ZIP copies of `main` by reading the code and running temporary tests. Fixes were written with Claude.

| # | Seriousness | File | What is wrong | Fix required | Status |
|---|---|---|---|---|---|
| 1 | High | monitor/checker.py | Redirect handling: an expected redirect status (301, 302, 303, 307, 308) was followed instead of validated | Validate the redirect response itself. Keep the address safety checks for every redirect that is followed | Fixed, 3 tests |
| 2 | High | monitor/checker.py | Oversized JSON response was reported as invalid JSON because it was cut off | Show "Response is too large", only when a required field is configured | Fixed, 3 tests |
| 3 | Medium | monitor/checker.py | Deleting an endpoint while its check runs raises `Endpoint.DoesNotExist` | Handle it without an error page, also in Run all | Fixed, 2 tests |
| 4 | Low | monitor/forms.py | No upper limit on the maximum response time | Limit to 10000 in the form and explain it. Check if a migration is needed and what happens to larger values | Fixed, 4 tests. No migration |
| 5 | Low | monitor/checker.py | Valid JSON that is not an object gets an unclear reason | Say that the JSON response must be an object | Fixed, 2 tests |
| 6 | Medium | monitor/checker.py | A response shorter than its `Content-Length` is not reported as incomplete | Fail with a clear message, but not for responses cut by the app's own size limit | Fixed, 2 tests |
| 7 | Low | monitor/checker.py | A compressed response gives a misleading "not valid JSON" | Report that the encoding is unsupported | Fixed, 3 tests |
| 8 | Medium | monitor/lockout.py | One address could try many different usernames without being blocked | A second limit of 20 failures for each IP address | Fixed, with tests |
| 9 | Medium | monitor/views.py | A logged-in user can run checks without limit | Allow one run per endpoint every few seconds | Open |
| 10 | Low | monitor/models.py | 83 database queries per page with 20 endpoints | Load the latest results once | Open |
| 11 | Low | monitor/models.py | Check results and login attempts are never cleaned up | Delete old rows | Open |
| 12 | Low | sentinel/settings.py | HTTPS redirect and HSTS are not set in Django | Turn on, or record that the host handles it | Open |
| 13 | Low | monitor/safety.py | Only the first IP address of a domain is tried | Try the other checked addresses | Open |
