import os

PATH = os.path.dirname(__file__) + os.sep
# The homework app keeps its own database file so it can be exported as a .db.
DB_NAME = "tracker.db"
PATH_DB = PATH + DB_NAME
# The original blog database (categories / posts / users) stays where it was.
