from src import models as sqlite_models

DATABASE = sqlite_models.DATABASE


def initialize_database():
    sqlite_models.DATABASE = DATABASE
    return sqlite_models.initialize_database()


def fetch_one(query, values=()):
    sqlite_models.DATABASE = DATABASE
    return sqlite_models.fetch_one(query, values)


def fetch_all(query, values=()):
    sqlite_models.DATABASE = DATABASE
    return sqlite_models.fetch_all(query, values)


def execute(query, values=()):
    sqlite_models.DATABASE = DATABASE
    return sqlite_models.execute(query, values)
