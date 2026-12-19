from .auth import auth_bp
from .teacher import teacher_bp
from .student import student_bp
from .quiz import quiz_bp
from .banks import banks_bp
from .deletions import deletions_bp
from .profile import profile_bp
from routes.edit import edit_bp


def register_controllers(app):
    app.register_blueprint(auth_bp)
    app.register_blueprint(teacher_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(quiz_bp)
    app.register_blueprint(banks_bp)
    app.register_blueprint(deletions_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(edit_bp)
