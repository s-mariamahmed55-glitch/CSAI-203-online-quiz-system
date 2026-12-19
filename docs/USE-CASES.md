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

## UC-FR22 - Filter quizzes by duration

**Actor:** Student (logged in).

**Preconditions:**
- The student is logged in with the student role.
- At least one quiz exists and is published.

**Main flow:**
1. The student opens the student dashboard (`/student`).
2. The system shows the search box, the minimum duration box and the maximum duration box.
3. The student types a minimum duration, a maximum duration, or both, and presses Search.
4. The system reads `min_duration` and `max_duration` from the query string and checks them: whole numbers, not negative, and the minimum not greater than the maximum.
5. The system selects the published quizzes whose duration is greater than or equal to the minimum and less than or equal to the maximum.
6. The system shows the matching quizzes and repeats the applied range on the page ("Filtered by duration: between 5 and 10 minutes").

**Alternative flows:**
- 3a. Only a minimum is given: every published quiz with that duration or more is shown.
- 3b. Only a maximum is given: every published quiz with that duration or less is shown.
- 3c. A title search is typed as well: both conditions are applied to the same query.
- 4a. A value is not a whole number: the system shows "Minimum duration must be a whole number of minutes." and asks the student to fix the values before any result is shown.
- 4b. A value is negative: the system shows "Minimum duration cannot be negative."
- 4c. The minimum is greater than the maximum: the system shows "Minimum duration cannot be greater than maximum duration."
- 6a. Nothing matches the range: the system shows "No published quizzes have a duration of 100 minutes or more." (or the matching wording for the range that was used).
- 6b. Nothing matches a title search combined with a range: the message mentions both the text and the range.

**Postconditions:**
- No data is changed. The page lists published quizzes inside the requested duration range only.
- An unpublished quiz never appears, whatever the duration or the title.

**Business rules:**
- Duration is in whole minutes and is the same value the teacher entered (FR4).
- The `published = 1` condition is part of the query, so it cannot be bypassed by a filter.
- The minimum is inclusive and the maximum is inclusive.

## Affected routes

| route | method | blueprint | what changed for FR21 |
|---|---|---|---|
| `/student` | GET | student | reads the optional `q`, `min_duration` and `max_duration` parameters |
| `/student?q=<text>` | GET | student | title search (FR21) |
| `/student?min_duration=<n>&max_duration=<n>` | GET | student | duration filter (FR22) |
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
