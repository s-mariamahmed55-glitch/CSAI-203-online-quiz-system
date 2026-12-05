import os
from flask import Flask
from models import initialize_database
from controllers import controller


def create_app(test_config=None):
    app = Flask(__name__)

    app.config.update(
        SECRET_KEY=os.environ.get(
            "SECRET_KEY",
            "development-key-change-before-deployment"
        ),
        TEACHER_REGISTRATION_CODE=os.environ.get(
            "TEACHER_REGISTRATION_CODE",
            "teacher-demo-203"
        )
    )

    if test_config:
        app.config.update(test_config)

    initialize_database()
    app.register_blueprint(controller)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
=======
from flask import Flask, redirect, url_for, session
from models import db
from models.user import User
from controllers.bank_controller import bank_bp
from controllers.quiz_controller import quiz_bp

app = Flask(__name__)
app.secret_key = 'csai203-quiz-secret-key'

basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'quiz_system.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

app.register_blueprint(bank_bp)
app.register_blueprint(quiz_bp)


@app.route('/')
def index():
    session['user_id'] = 1
    return redirect(url_for('bank.manage_banks'))


with app.app_context():
    db.create_all()
    if not User.query.first():
        default_instructor = User(
            full_name='Mariam Yasser',
            email='mariam@university.edu',
            password_hash='hashed_password',
            role='Instructor'
        )
        db.session.add(default_instructor)
        db.session.commit()

if __name__ == '__main__':
    app.run(debug=True)
