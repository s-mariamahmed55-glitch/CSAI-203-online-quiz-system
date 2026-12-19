# Database schema

The project uses SQLite. The file is `quiz_system.db` in the project folder,
or whatever `DATABASE_PATH` points to. Tables are created automatically on
startup by `models.initialize_database()`, so there is nothing to import by hand.

## Repository access

Controllers use `RepositoryFactory` for user authentication and teacher-owned
grade reporting. `UserRepository`, `QuizRepository`, and `AttemptRepository`
all call the shared `models.get_connection()` function, so they use the same
configured SQLite database, application factory settings, migrations, and test
fixtures. Repository queries are parameterized and close their connections.

`AttemptRepository` reports only `submitted` attempts; active and expired
attempts are deliberately excluded from the HTML report and CSV export.

```mermaid
classDiagram
    class RepositoryFactory {
        +get_repository(entity_type)
    }
    class UserRepository {
        +create(name, email, password_hash, role)
        +get_by_email(email)
    }
    class QuizRepository {
        +get_by_id(quiz_id)
        +get_owned_by(quiz_id, teacher_id)
    }
    class AttemptRepository {
        +get_grades_for_quiz(quiz_id)
        +get_score_distribution(quiz_id)
    }
    RepositoryFactory ..> UserRepository
    RepositoryFactory ..> QuizRepository
    RepositoryFactory ..> AttemptRepository
    UserRepository ..> models.get_connection
    QuizRepository ..> models.get_connection
    AttemptRepository ..> models.get_connection
```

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
