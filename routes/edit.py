
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, session, abort, flash
)

from models import get_db

edit_bp = Blueprint("edit", __name__, url_prefix="/instructor")


def check_instructor():
    if not session.get("user_id"):
        abort(401)

    if str(session.get("role", "")).lower() != "instructor":
        abort(403)


def get_owned_bank(bank_id):
    db = get_db()

    return db.execute("""
        SELECT *
        FROM QUESTION_BANKS
        WHERE bank_id = ? AND instructor_id = ?
    """, (bank_id, session["user_id"])).fetchone()


def get_owned_quiz(quiz_id):
    db = get_db()

    return db.execute("""
        SELECT *
        FROM QUIZZES
        WHERE quiz_id = ? AND instructor_id = ?
    """, (quiz_id, session["user_id"])).fetchone()


@edit_bp.route("/question-banks/<int:bank_id>/edit",
               methods=["GET", "POST"])
def edit_question_bank(bank_id):

    check_instructor()

    db = get_db()
    bank = get_owned_bank(bank_id)

    if bank is None:
        abort(404)

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()

        if not title:
            flash("Question bank title is required.", "error")
            return render_template(
                "edit_question_bank.html", bank=bank
            )

        db.execute("""
            UPDATE QUESTION_BANKS
            SET title = ?, description = ?
            WHERE bank_id = ? AND instructor_id = ?
        """, (
            title,
            description,
            bank_id,
            session["user_id"]
        ))

        db.commit()

        flash("Question bank updated successfully!", "success")

        return redirect(
            url_for("edit.edit_question_bank", bank_id=bank_id)
        )

    return render_template(
        "edit_question_bank.html",
        bank=bank
    )


@edit_bp.route("/quizzes/<int:quiz_id>/edit",
               methods=["GET", "POST"])
def edit_quiz(quiz_id):

    check_instructor()

    db = get_db()
    quiz = get_owned_quiz(quiz_id)

    if quiz is None:
        abort(404)

    if str(quiz["status"]).lower() != "draft":
        abort(403, description="Published quizzes cannot be edited.")

    if request.method == "POST":

        title = request.form.get("title", "").strip()

        try:
            duration = int(request.form.get("duration_minutes", "0"))
        except (ValueError, TypeError):
            duration = 0

        if not title or duration <= 0:
            flash(
                "Enter a valid title and positive duration.",
                "error"
            )
            return render_template(
                "edit_quiz.html", quiz=quiz
            )

        db.execute("""
            UPDATE QUIZZES
            SET title = ?, duration_minutes = ?
            WHERE quiz_id = ?
            AND instructor_id = ?
            AND LOWER(status) = 'draft'
        """, (
            title,
            duration,
            quiz_id,
            session["user_id"]
        ))

        db.commit()

        flash("Quiz updated successfully!", "success")

        return redirect(
            url_for("edit.edit_quiz", quiz_id=quiz_id)
        )

    return render_template(
        "edit_quiz.html",
        quiz=quiz
    )




@edit_bp.route("/questions/<int:question_id>/edit",
               methods=["GET", "POST"])
def edit_question(question_id):

    check_instructor()

    db = get_db()

    question = db.execute("""
        SELECT Q.*
        FROM QUESTIONS Q
        JOIN QUESTION_BANKS B
        ON Q.bank_id = B.bank_id
        WHERE Q.question_id = ?
        AND B.instructor_id = ?
    """, (
        question_id,
        session["user_id"]
    )).fetchone()

    if question is None:
        abort(404)

    # Do not allow editing a question used in a published quiz.
    published = db.execute("""
        SELECT 1
        FROM QUIZ_QUESTIONS QQ
        JOIN QUIZZES QZ
        ON QQ.quiz_id = QZ.quiz_id
        WHERE QQ.question_id = ?
        AND LOWER(QZ.status) = 'published'
        LIMIT 1
    """, (question_id,)).fetchone()

    if published:
        abort(
            403,
            description="Questions in published quizzes cannot be edited."
        )

    options = db.execute("""
        SELECT *
        FROM OPTIONS
        WHERE question_id = ?
        ORDER BY option_label
    """, (question_id,)).fetchall()

    if request.method == "POST":

        question_text = request.form.get(
            "question_text", ""
        ).strip()

        labels = ["A", "B", "C", "D"]

        option_values = {
            label: request.form.get(
                "option_" + label, ""
            ).strip()
            for label in labels
        }

        correct = request.form.get("correct_option")

        if (
            not question_text
            or not all(option_values.values())
            or correct not in labels
            or len(options) != 4
        ):
            flash("Please complete all question fields.", "error")

            return render_template(
                "edit_question.html",
                question=question,
                options=options
            )

        try:
            db.execute("""
                UPDATE QUESTIONS
                SET question_text = ?
                WHERE question_id = ?
            """, (question_text, question_id))

            for label in labels:
                db.execute("""
                    UPDATE OPTIONS
                    SET option_text = ?, is_correct = ?
                    WHERE question_id = ? AND option_label = ?
                """, (
                    option_values[label],
                    int(label == correct),
                    question_id,
                    label
                ))

            db.commit()

        except Exception:
            db.rollback()
            raise

        flash("Question updated successfully!", "success")

        return redirect(
            url_for(
                "edit.edit_question",
                question_id=question_id
            )
        )

    return render_template(
        "edit_question.html",
        question=question,
        options=options
    )
