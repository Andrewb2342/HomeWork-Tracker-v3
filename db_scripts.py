import os
import sqlite3
from settings import *

conn = None
cursor = None

def open_db():
    global conn, cursor
    conn = sqlite3.connect(PATH_DB)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON")

def close_db():
    if cursor:
        cursor.close()
    if conn:
        conn.close()

def execute(query, params= None):
    if params is None:
        cursor.execute(query)
    else:
        cursor.execute(query, params)
    conn.commit()

def create_tables():
    open_db()
    execute('''
            CREATE TABLE IF NOT EXISTS subjects(
                subject_id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_name TEXT NOT NULL,
                position INTEGER NOT NULL DEFAULT 0
            )
        ''')
    execute('''
            CREATE TABLE IF NOT EXISTS tasks(
                task_id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_id INTEGER NOT NULL,
                day INTEGER NOT NULL DEFAULT 0,
                text TEXT NOT NULL,
                done INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (subject_id) REFERENCES subjects(subject_id)
                    ON UPDATE CASCADE
                    ON DELETE CASCADE
            )
        ''')
    execute('''
            CREATE TABLE IF NOT EXISTS categories(
                category_id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_name TEXT NOT NULL
            )
        ''')
    execute('''
            CREATE TABLE IF NOT EXISTS users(
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                image TEXT,
                login TEXT NOT NULL,
                password TEXT NOT NULL,
                description_short TEXT,
                description TEXT
            )
        ''')
    execute('''
            CREATE TABLE IF NOT EXISTS posts(
                post_id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER NOT NULL,
                text TEXT NOT NULL,
                datetime TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories(category_id)
                    ON UPDATE CASCADE
                    ON DELETE CASCADE
            )
        ''')
    close_db()

def get_user():
    open_db()
    cursor.execute("SELECT * FROM users")
    user = cursor.fetchone()
    close_db()
    return user

def get_categories():
    open_db()
    cursor.execute("SELECT * FROM categories ORDER BY category_id")
    categories = cursor.fetchall()
    close_db()
    return categories

def get_posts(category_id):
    open_db()
    cursor.execute('''
        SELECT * FROM posts, categories WHERE posts.category_id = categories.category_id 
        AND posts.category_id = (?)
    ''', [category_id]
    )
    posts = cursor.fetchall()
    close_db()
    return posts


def add_category(category_name):
    open_db()
    execute("INSERT INTO categories (category_name) VALUES (?)", [category_name])
    close_db()

def add_post(category_id, text, datetime = None):
    open_db()
    if datetime is None:
        execute('''
            INSERT INTO posts (category_id, text) VALUES (?,?)
        ''', [category_id, text]
        )
    else:
        execute('''
            INSERT INTO posts (category_id, text, datetime) VALUES (?,?,?)
        ''', [category_id, text, datetime]
        )
    close_db()


# name TEXT,
# image TEXT,
# login TEXT NOT NULL,
# password TEXT NOT NULL,
# description_short TEXT,
# description TEXT
def add_user(login, password, name = None, image = None,  description_short = None, description = None):
    open_db()
    if name is None and image is None and description_short is None and description is None:
        execute('''
            INSTERT INTO users (login, password) VALUES (?,?)
        ''', [login, password]
        )
    close_db()

def clear_tables():
    open_db()
    execute("DELETE FROM posts")
    execute("DELETE FROM categories")
    execute("DELETE FROM sqlite_sequence WHERE name = 'post'")
    execute("DELETE FROM sqlite_sequence WHERE name = 'categories'")
    close_db()

# ---------------- HomeWork Calendar ----------------

DEFAULT_SUBJECTS = ['Band', 'Navigate 9', 'ROBOTICS', 'History', 'Spanish', 'Free Time']


def seed_subjects():
    """Add the starter subjects once, only when the table is empty."""
    open_db()
    cursor.execute("SELECT COUNT(*) AS n FROM subjects")
    empty = cursor.fetchone()['n'] == 0
    if empty:
        for i, name in enumerate(DEFAULT_SUBJECTS):
            execute("INSERT INTO subjects (subject_name, position) VALUES (?, ?)", [name, i])
    close_db()


def get_subjects():
    open_db()
    cursor.execute("SELECT * FROM subjects ORDER BY position, subject_id")
    subjects = cursor.fetchall()
    close_db()
    return subjects


def get_grid_rows():
    """The saved grid: one row per class, each with 7 cells of tasks (with done state)."""
    open_db()
    subjects = cursor.execute("SELECT subject_id, subject_name FROM subjects ORDER BY position, subject_id").fetchall()
    cursor.execute("SELECT * FROM tasks ORDER BY task_id")
    rows = cursor.fetchall()
    close_db()
    by_subject = {}
    for row in rows:
        by_subject.setdefault(row['subject_id'], {d: [] for d in range(7)})
        by_subject[row['subject_id']][row['day']].append(row)
    return [
        {
            'subject_id': s['subject_id'],
            'subject_name': s['subject_name'],
            'cells': by_subject.get(s['subject_id'], {d: [] for d in range(7)}),
        }
        for s in subjects
    ]


def save_grid(rows):
    """Write the grid to tracker.db, keeping the ticked (done) state.

    rows: list of {subject_id, cells: {day: [{'text': str, 'done': 0/1}, ...]}}.
    The done state comes from the page (the ticked lines posted with the grid);
    tasks whose text is no longer in the box are removed.
    """
    open_db()
    execute("DELETE FROM tasks")
    for row in rows:
        sid = row['subject_id']
        for day, items in row['cells'].items():
            if not (0 <= day <= 6):
                continue
            for item in items:
                text = (item.get('text') or '').strip()
                if text:
                    execute("INSERT INTO tasks (subject_id, day, text, done) VALUES (?, ?, ?, ?)",
                            [sid, day, text, 1 if item.get('done') else 0])
    close_db()


def get_tasks():
    """All tasks, keyed by subject_id -> day (0=Sunday ... 6=Saturday)."""
    open_db()
    cursor.execute("SELECT * FROM tasks ORDER BY task_id")
    rows = cursor.fetchall()
    close_db()
    tasks = {}
    for row in rows:
        tasks.setdefault(row['subject_id'], {d: [] for d in range(7)})
        tasks[row['subject_id']][row['day']].append(row)
    return tasks


def add_task(subject_id, day, text):
    open_db()
    execute("INSERT INTO tasks (subject_id, day, text) VALUES (?, ?, ?)", [subject_id, day, text])
    close_db()


def toggle_task(task_id):
    open_db()
    execute("UPDATE tasks SET done = 1 - done WHERE task_id = ?", [task_id])
    close_db()


def delete_task(task_id):
    open_db()
    execute("DELETE FROM tasks WHERE task_id = ?", [task_id])
    close_db()


def add_subject(subject_name):
    open_db()
    cursor.execute("SELECT COALESCE(MAX(position), -1) + 1 AS p FROM subjects")
    pos = cursor.fetchone()['p']
    execute("INSERT INTO subjects (subject_name, position) VALUES (?, ?)", [subject_name, pos])
    close_db()


def rename_subject(subject_id, subject_name):
    open_db()
    execute("UPDATE subjects SET subject_name = ? WHERE subject_id = ?", [subject_name, subject_id])
    close_db()


def delete_subject(subject_id):
    """Removes the subject and, by cascade, its tasks."""
    open_db()
    execute("DELETE FROM subjects WHERE subject_id = ?", [subject_id])
    close_db()


def move_subject(subject_id, direction):
    """Swap a subject with its neighbour. direction: -1 up, +1 down."""
    open_db()
    cursor.execute("SELECT subject_id, position FROM subjects ORDER BY position, subject_id")
    rows = cursor.fetchall()
    ids = [r['subject_id'] for r in rows]
    if subject_id not in ids:
        close_db()
        return
    i = ids.index(subject_id)
    j = i + direction
    if j < 0 or j >= len(ids):
        close_db()
        return
    ids[i], ids[j] = ids[j], ids[i]
    for pos, sid in enumerate(ids):
        execute("UPDATE subjects SET position = ? WHERE subject_id = ?", [pos, sid])
    close_db()


def export_db_bytes():
    """Copy of the whole homework database file, as bytes (for downloading)."""
    open_db()
    data = conn.serialize()
    close_db()
    return data


def import_db_bytes(data):
    """Replace the homework database with the bytes of an uploaded .db file."""
    import tempfile
    # Validate first: it must be a readable SQLite file with the two tables.
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        f.write(data)
        tmp_path = f.name
    try:
        check = sqlite3.connect(tmp_path)
        names = {r[0] for r in check.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        check.close()
        if not {"subjects", "tasks"} <= names:
            raise ValueError("This .db file has no subjects/tasks tables.")
        with open(PATH_DB, "wb") as f:
            f.write(data)
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
    create_tables()
    seed_subjects()


def show_posts(category_id):
    posts = get_posts(category_id)
    for post in posts:
        print("Текст:", post['text'])
        print("Категорія:", post['category_name'])
        print("Дата публікації:", post['datetime'])
        print("-" * 15)
    return posts

if __name__ == "__main__":
    create_tables()
    clear_tables()
    add_category('Кулінарія')
    add_category('Огляди')
    add_post(1, 'Короткий рецепт на 5 слів')
    add_post(1, 'Піца')
    add_post(1, 'Паста')
    show_posts(1)
