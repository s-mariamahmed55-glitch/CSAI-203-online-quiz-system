# CSAI-203-online-quiz-system
CSAI 203 course project


# CSAI-203 Phase 4
## Online Quiz System

This project implements Phase 4 requirements of the Online Quiz System.

### Implemented Requirements

#### FR4 - Quiz Duration
- Teachers can set quiz duration.
- Duration must be a positive number.
- Quiz duration is stored in the database.
- A timer is applied when a student starts a quiz.
- The server checks the deadline when the student submits.

#### FR13 - Publish Quiz
- Teachers have a dashboard.
- Teachers can view published and unpublished quizzes.
- A quiz must contain at least one question before publishing.
- Published quizzes cannot be modified through the question-management page.

#### FR14 - Take Quiz
- Students have a dashboard.
- Students can view published quizzes.
- Starting a quiz creates an attempt.
- The attempt start time is recorded.
- Students cannot start unpublished quizzes.

### Technologies
- Python
- Flask
- SQLite
- HTML
- CSS
- JavaScript
- Pytest

### Installation

Install the required packages:

```bash
pip install -r requirements.txt
```

### Run the application

```bash
python app.py
```

Open the local Flask address shown in the terminal.

### Teacher registration

For this demonstration project, the default teacher registration code is:

`teacher-demo-203`

For a different code, set the environment variable:

`TEACHER_REGISTRATION_CODE`

### Run tests

```bash
pytest -q
```

### Important Note
This is an academic demonstration project. Production deployment requires additional security configuration, including a strong secret key and HTTPS.
=======
# CSAI-203 Online Quiz System

Flask MVC prototype for the Online Quiz & Auto-Grading System.

## Run the project

```powershell
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`, register as a student, and take the sample quiz. 
