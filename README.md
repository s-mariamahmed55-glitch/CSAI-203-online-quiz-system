# CSAI-203-online-quiz-system
CSAI 203 course project

Flask MVC prototype for the Online Quiz & Auto-Grading System.

## Run the project

```powershell
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`, register as a student, and take the sample quiz. See `docs/phase4_report.md` for the Phase 4 requirement traceability report.

## Run the tests

```powershell
python -m pytest -v
```

The tests use a temporary SQLite database and do not change your saved users or results.
