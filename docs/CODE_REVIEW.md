# Code review report

## 1. My own review

| # | Seriousness | File | What is wrong | Fix required | Status |
|---|---|---|---|---|---|
| 1 | Not rated yet | monitor/checker.py | Redirect handling: an expected redirect status (301, 302, 303, 307, 308) was followed instead of validated | Validate the redirect response itself. Keep the address safety checks for every redirect that is followed | Fixed, 3 tests |
| 2 | Not rated yet | monitor/checker.py | Oversized JSON response was reported as invalid JSON because it was cut off | Show "Response is too large", only when a required field is configured | Fixed, 3 tests |
| 3 | Not rated yet | monitor/checker.py | Deleting an endpoint while its check runs raises `Endpoint.DoesNotExist` | Handle it without an error page, also in Run all | Fixed, 2 tests |
| 4 | Not rated yet | monitor/forms.py | No upper limit on the maximum response time | Limit to 10000 in the form and explain it. Check if a migration is needed and what happens to larger values | Fixed, 4 tests. No migration |
| 5 | Not rated yet | monitor/checker.py | Valid JSON that is not an object gets an unclear reason | Say that the JSON response must be an object | Fixed, 2 tests |
| 6 | Not rated yet | monitor/checker.py | A response shorter than its `Content-Length` is not reported as incomplete | Fail with a clear message, but not for responses cut by the app's own size limit | Fixed, 2 tests |
| 7 | Not rated yet | monitor/checker.py | A compressed response gives a misleading "not valid JSON" | Report that the encoding is unsupported | Fixed, 3 tests |

### Found earlier, from the design document

| Seriousness | File | What is wrong | How I found it | What I did |
|---|---|---|---|---|
| High | monitor/lockout.py | One address can try many different usernames without being blocked | Reading the "Count by username and IP" row in DESIGN.md | Had it corrected: a second limit of 20 failures for each IP address, with tests |

## 2. AI review

Not added yet.
