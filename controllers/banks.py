from flask import Blueprint, render_template, request, redirect
from flask import url_for, flash, session

from models import get_connection
from controllers.teacher import teacher_required

banks_bp = Blueprint("banks", __name__)


@banks_bp.route("/banks", methods=["GET", "POST"])
@teacher_required
def manage_banks():
    db = get_connection()
    try:
        if request.method == "POST":
            title = request.form.get("title", "").strip()
            description = request.form.get("description", "").strip()

            if not title:
                flash("Enter a bank title.", "error")
                return redirect(url_for("banks.manage_banks"))

            db.execute(
                """
                INSERT INTO question_banks (title, description, owner_id)
                VALUES (?, ?, ?)
                """,
                (title, description, session["user_id"])
            )
            db.commit()

            flash("Question bank created.", "success")
            return redirect(url_for("banks.manage_banks"))

        banks = db.execute(
            """
            SELECT b.*,
                   (SELECT COUNT(*) FROM question_bank_questions
                    WHERE bank_id = b.id) AS question_count
            FROM question_banks b
            WHERE b.owner_id = ?
            ORDER BY b.id DESC
            """,
            (session["user_id"],)
        ).fetchall()

        questions_by_bank = {}
        for bank in banks:
            questions_by_bank[bank["id"]] = db.execute(
                """
                SELECT q.*
                FROM questions q
                JOIN question_bank_questions qbq ON qbq.question_id = q.id
                WHERE qbq.bank_id = ?
                ORDER BY q.id
                """,
                (bank["id"],)
            ).fetchall()

        return render_template(
            "banks.html",
            banks=banks,
            questions_by_bank=questions_by_bank
        )
    finally:
        db.close()


@banks_bp.route("/banks/<int:bank_id>/questions", methods=["POST"])
@teacher_required
def add_bank_question(bank_id):
    db = get_connection()
    try:
        bank = db.execute(
            "SELECT * FROM question_banks WHERE id = ? AND owner_id = ?",
            (bank_id, session["user_id"])
        ).fetchone()

        if not bank:
            flash("Question bank not found or not yours.", "error")
            return redirect(url_for("banks.manage_banks"))

        question_text = request.form.get("question_text", "").strip()
        options = [
            request.form.get("option_a", "").strip(),
            request.form.get("option_b", "").strip(),
            request.form.get("option_c", "").strip(),
            request.form.get("option_d", "").strip()
        ]
        correct_answer = request.form.get("correct_answer", "").strip().upper()

        if (
            not question_text
            or not all(options)
            or correct_answer not in ("A", "B", "C", "D")
        ):
            flash("Complete the question and all four options.", "error")
            return redirect(url_for("banks.manage_banks"))

        cursor = db.execute(
            """
            INSERT INTO questions
            (quiz_id, question_text, option_a, option_b,
             option_c, option_d, correct_answer)
            VALUES (NULL, ?, ?, ?, ?, ?, ?)
            """,
            (question_text, options[0], options[1],
             options[2], options[3], correct_answer)
        )

        db.execute(
            """
            INSERT INTO question_bank_questions (bank_id, question_id)
            VALUES (?, ?)
            """,
            (bank_id, cursor.lastrowid)
        )
        db.commit()

        flash("Question added to the bank.", "success")
        return redirect(url_for("banks.manage_banks"))
    finally:
        db.close()
