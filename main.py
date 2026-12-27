import io
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, send_file
from settings import *
from db_scripts import *

app = Flask(__name__)

# Make sure the tables exist and the starter subjects are there.
create_tables()
seed_subjects()

DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']


@app.route('/')
@app.route('/index')
def index():
    rows = get_grid_rows()
    saved = request.args.get('saved') == '1'
    return render_template("index.html", rows=rows, days=DAYS, saved=saved)


@app.route('/save', methods=['POST'])
def save():
    """Write the whole grid (as typed into the text boxes) to tracker.db."""
    rows = []
    for s in get_subjects():
        sid = s['subject_id']
        cells = {}
        for day in range(7):
            raw = request.form.get(f'cell-{sid}-{day}', '')
            lines = [line.strip() for line in raw.splitlines() if line.strip()]
            # The ticked lines were posted as a comma list of line numbers (1-based).
            ticked = {int(n) for n in request.form.get(f'done-{sid}-{day}', '').split(',') if n.strip().isdigit()}
            cells[day] = [{'text': line, 'done': 1 if i + 1 in ticked else 0} for i, line in enumerate(lines)]
        rows.append({'subject_id': sid, 'cells': cells})
    save_grid(rows)
    return redirect(url_for('index', saved='1'))


@app.route('/toggle/<int:task_id>')
def toggle(task_id):
    toggle_task(task_id)
    return redirect(url_for('index'))


@app.route('/delete/<int:task_id>')
def delete(task_id):
    delete_task(task_id)
    return redirect(url_for('index'))


@app.route('/subjects')
def subjects():
    return render_template("subjects.html", subjects=get_subjects())


@app.route('/subjects/add', methods=['POST'])
def subject_add():
    name = (request.form.get('subject_name') or '').strip()
    if name:
        add_subject(name)
    return redirect(url_for('subjects'))


@app.route('/subjects/rename/<int:subject_id>', methods=['POST'])
def subject_rename(subject_id):
    name = (request.form.get('subject_name') or '').strip()
    if name:
        rename_subject(subject_id, name)
    return redirect(url_for('subjects'))


@app.route('/subjects/move/<int:subject_id>/<direction>')
def subject_move(subject_id, direction):
    if direction in ('up', 'down'):
        move_subject(subject_id, -1 if direction == 'up' else 1)
    return redirect(url_for('subjects'))


@app.route('/subjects/delete/<int:subject_id>', methods=['POST'])
def subject_delete(subject_id):
    delete_subject(subject_id)
    return redirect(url_for('subjects'))


@app.route('/export')
def export():
    from datetime import date
    data = export_db_bytes()
    return send_file(
        io.BytesIO(data),
        mimetype="application/x-sqlite3",
        as_attachment=True,
        download_name=f"tracker-{date.today().isoformat()}.db",
    )


@app.route('/import', methods=['POST'])
def import_db():
    f = request.files.get('db_file')
    if f and f.filename:
        try:
            import_db_bytes(f.read())
        except (ValueError, sqlite3.DatabaseError) as e:
            return render_template("subjects.html", subjects=get_subjects(), error=str(e))
    return redirect(url_for('subjects'))


@app.route('/about')
def about():
    return render_template("about.html")

@app.route('/hwt')
def hwt():
    return render_template("hwt.html")

@app.route('/hwt2')
def hwt2():
    return render_template("hwt2.html")


if __name__ == "__main__":
    app.run(debug=True)
