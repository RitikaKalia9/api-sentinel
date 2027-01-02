# Code review report

## 1. My own review

To be written by me.

| Seriousness | File | What is wrong | How I found it | What I did |
|---|---|---|---|---|
| High | monitor/lockout.py | One address can try many different usernames without being blocked | Reading the "Count by username and IP" row in DESIGN.md | Had it corrected: a second limit of 20 failures for each IP address, with tests |

## 2. AI review

Findings from an AI review, as I gave them to Claude on 2 January 2027. The
review did not rate how serious they are.

| Seriousness | File | What is wrong | Suggested fix | What I decided |
|---|---|---|---|---|
| Not rated | monitor/checker.py | An expected redirect status could never pass, because the redirect was followed | Judge that reply instead of following it | Fix. Done with 3 tests |
| Not rated | monitor/checker.py | A JSON body over the size limit was cut off and reported as "not valid JSON" | Show "Response is too large" when a required field is set | Fix. Done with 3 tests |
