# AI Usage Log: API Sentinel

| Date | AI tool | Key prompt | Result | Errors found | Corrections made |
|---|---|---|---|---|---|
| 29 Dec 2026 | Claude | "Start by checking my Jira setup" | Suggested a 3-failures story and a backlog item for scheduled checks | 3-failures rule was not clearly covered by any task | Added AS-22 and AS-25 |
| 29 Dec 2026 | Claude | "do i need to keep full chats" (AI log) | Suggested a short log table | Suggested columns did not fully match the project brief | Added "Errors found" and "Corrections made" columns on 30 Dec |
| 29 Dec 2026 | Claude | "explain now what to do" (Jira backlog PDF) | Found problems in the backlog | AS-13 had the wrong title and the testing task was missing. Claude had wrongly told me to create a sprint that already existed | Renamed AS-13, added AS-23, used the existing Sprint 1 |
| 29 Dec 2026 | Claude | "there is no option to set priority" | Suggested other places to set it | AS-25 still showed High | Claude set it to Low after my approval |
| 29-30 Dec 2026 | Claude with Jira connected | Acceptance criteria for each story | Drafted criteria and added them to AS-9 to AS-14, AS-20 and AS-22 (I pasted AS-8) | To check | To check |
| 30 Dec 2026 | Claude | "make it" (requirements document) | Wrote the requirements part of the Requirements and Design document | To check | To check |
| 30 Dec 2026 | Claude | Screen layouts | Drew five screens | Endpoint list did not clearly show each endpoint's health (I noticed this) | Added health, last checked, response time and reason |
| 30 Dec 2026 | Another AI tool (add name) | Review of the screens | Asked for HTTP method, headers, request body, expected JSON value and better health display | Listed features that are not required. Marked some covered items as only partial | Accepted the health display. Rejected the new fields to keep scope within the time |
| 30 Dec 2026 | Claude | Data model and architecture | Added data model tables and an architecture diagram to the design document | To check | Approved the requirements and design. Chose SQLite locally and PostgreSQL when deployed |
| 30 Dec 2026 | Claude | "cant u give full project zip" | Generated the Django code, tests and README from the approved design | To check | To check (run it, test it, review the code) |
| 2 Jan 2027 | Claude | "first read the code, README and docs/ and run the tests" then "lets use push methos" | Step 1: pinned versions, added Python version and Gunicorn settings, removed an unneeded CSRF setting, rewrote README deployment steps, added 2 tests. 19 tests passed on SQLite and PostgreSQL 16 in Claude's workspace | README deployment steps left out the login setup and environment variable details; the CSRF setting gave a useless value for `.onrender.com` | Changes pushed to branch step1-deploy. To check |
| 2 Jan 2027 | Claude | Step 2 of my plan: uptime % and average response time (last 100 runs) | Added a stats method, two columns on the endpoint list, README text and 5 tests. 24 tests passed in Claude's workspace | To check | I merged step 1 and answered the 2 questions on it. Step 2 pushed to branch step2-uptime, to check |
