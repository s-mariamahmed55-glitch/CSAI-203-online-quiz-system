# Database schema and seed data

The project uses SQLite. The file is `quiz_system.db` in the project folder,
or whatever `DATABASE_PATH` points to. Tables are created automatically on
startup by `models.initialize_database()`, so there is nothing to import by hand.

## Tables

### users
| column | type | notes |
|---|---|---|
| id | INTEGER | primary key |
| name | TEXT | not null |
| email | TEXT | unique, not null |
| password_hash | TEXT | not null, hashed with werkzeug |
| role | TEXT | `teacher` or `student` |

### quizzes
| column | type | notes |
|---|---|---|
| id | INTEGER | primary key |
| teacher_id | INTEGER | owner of the quiz, references users(id) |
| title | TEXT | not null |
| description | TEXT | optional |
| duration | INTEGER | minutes, `CHECK (duration > 0)` |
| published | INTEGER | 0 = draft, 1 = visible to students |
| created_at | TEXT | default CURRENT_TIMESTAMP |

### questions
| column | type | notes |
|---|---|---|
| id | INTEGER | primary key |
| quiz_id | INTEGER | NULL when the question lives only in a question bank |
| question_text | TEXT | not null |
| option_a .. option_d | TEXT | not null |
| correct_answer | TEXT | one of A, B, C, D |

### question_banks
| column | type | notes |
|---|---|---|
| id | INTEGER | primary key |
| title | TEXT | not null |
| description | TEXT | optional |
| owner_id | INTEGER | references users(id) |
| created_at | TEXT | default CURRENT_TIMESTAMP |

### question_bank_questions
| column | type | notes |
|---|---|---|
| bank_id | INTEGER | references question_banks(id), ON DELETE CASCADE |
| question_id | INTEGER | references questions(id), ON DELETE CASCADE |

Primary key is the pair (bank_id, question_id). This is the link that makes a
question reusable: the same question can sit in a bank and in a quiz.

### attempts
| column | type | notes |
|---|---|---|
| id | INTEGER | primary key |
| user_id | INTEGER | the student |
| quiz_id | INTEGER | the quiz being taken |
| started_at | TEXT | set when the student presses Start |
| submitted_at | TEXT | set on submit or expiry |
| score | INTEGER | number of correct answers |
| status | TEXT | `in_progress`, `submitted` or `expired` |

### answers
| column | type | notes |
|---|---|---|
| id | INTEGER | primary key |
| attempt_id | INTEGER | references attempts(id), ON DELETE CASCADE |
| question_id | INTEGER | references questions(id) |
| selected_option | TEXT | A, B, C, D or NULL if left empty |

`answers` is what makes a question "used": a question that students already
answered cannot be deleted.

## Ownership rules (FR12)

- A quiz belongs to the teacher in `quizzes.teacher_id`.
- A question bank belongs to the teacher in `question_banks.owner_id`.
- A question belongs to the teacher who owns its quiz, or to the teacher who
  owns a bank it sits in.
- Deletion is refused with a message when the row belongs to someone else.
- Deleting a quiz also deletes its questions, its bank links, its attempts and
  the answers inside those attempts.
- Deleting a question is refused when a student already answered it, or when it
  is also used by another teacher's bank.
- Deleting a bank deletes the questions that lived only in that bank.

## Seed data

`python seed.py` fills an empty database with:

- a teacher account: `teacher@example.com` / `pass1234`
- a question bank "Python Basics Bank" with 2 questions
- a published quiz "Python Basics Quiz" (10 minutes, 2 questions)

It does nothing if the database already contains users. To start over, delete
`quiz_system.db` and run `python app.py` again.
