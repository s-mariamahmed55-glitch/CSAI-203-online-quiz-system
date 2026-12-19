# Use case descriptions

Ready to paste into the SRS.

## UC-FR21 - Search published quizzes

**Actor:** Student (logged in).

**Preconditions:**
- The student is logged in with the student role.
- At least one quiz exists in the system (published or not).

**Main flow:**
1. The student opens the student dashboard (`/student`).
2. The system lists every published quiz with its title, description, duration and question count.
3. The student types part of a quiz title in the search box and presses Search.
4. The system reads the typed text from the `q` query parameter.
5. The system selects the quizzes whose `published` flag is 1 and whose title contains the typed text, ignoring upper and lower case.
6. The system shows the matching quizzes in the same card layout, with the typed text still in the search box.

**Alternative flows:**
- 3a. The search box is empty or the student presses Show all: the system lists every published quiz (back to step 2).
- 6a. No published quiz title contains the typed text: the system shows the message "No published quizzes match "<text>". Try another word." and no quiz cards.
- 2a. No quiz is published yet and the search box is empty: the system shows "No published quizzes are available."
- 1a. The user is not logged in: the system redirects to the login page.
- 1b. The logged-in user is a teacher: the system refuses access and redirects to the teacher dashboard.

**Postconditions:**
- No data is changed. The page shows only published quizzes that match the typed text.
- A quiz that is not published is never shown, even when its title matches the text.

**Business rules:**
- Search is by title only, partial match, case insensitive.
- The `published` condition is part of the query itself, so an unpublished quiz cannot appear in a search result.

## Affected routes

| route | method | blueprint | what changed for FR21 |
|---|---|---|---|
| `/student` | GET | student | reads the optional `q` parameter and filters the query |
| `/student?q=<text>` | GET | student | same route, filtered result |
| `/quiz/<id>/start` | POST | quiz | unchanged, still refuses an unpublished quiz |
| `/teacher` | GET | teacher | unchanged, still lists published and unpublished quizzes |
| `/login`, `/register`, `/logout`, `/` | GET/POST | auth | unchanged |

## Blueprint layout (Person 1 code item)

| blueprint | file | routes |
|---|---|---|
| auth | controllers/auth.py | `/`, `/register`, `/login`, `/logout` |
| teacher | controllers/teacher.py | `/teacher`, `/quiz/create`, `/quiz/<id>/questions`, `/quiz/<id>/publish` |
| student | controllers/student.py | `/student` (with the FR21 search) |
| quiz | controllers/quiz.py | `/quiz/<id>/start`, `/attempt/<id>` |
| banks | controllers/banks.py | `/banks`, `/banks/<id>/questions` |
| deletions | controllers/deletions.py | `/quiz/<id>/delete`, `/question/<id>/delete`, `/banks/<id>/delete` |

All blueprints are registered in one place: `controllers/__init__.py` (`register_controllers`).
