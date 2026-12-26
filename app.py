from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = "change-this-secret-key"
DB_PATH = Path(__file__).with_name("library.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                category TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity >= 0)
            );
            CREATE TABLE IF NOT EXISTS issues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id INTEGER NOT NULL,
                student_name TEXT NOT NULL,
                issue_date TEXT NOT NULL DEFAULT (date('now')),
                return_date TEXT,
                status TEXT NOT NULL DEFAULT 'Issued',
                FOREIGN KEY(book_id) REFERENCES books(id)
            );
        """)


@app.route("/")
def portfolio():
    return render_template("portfolio.html")

@app.route("/dashboard")
def dashboard():
    with get_db() as conn:
        total_titles = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        available = conn.execute("SELECT COALESCE(SUM(quantity),0) FROM books").fetchone()[0]
        issued = conn.execute("SELECT COUNT(*) FROM issues WHERE status='Issued'").fetchone()[0]
        recent = conn.execute("""
            SELECT issues.*, books.title FROM issues
            JOIN books ON books.id=issues.book_id
            ORDER BY issues.id DESC LIMIT 5
        """).fetchall()
    return render_template("index.html", total_titles=total_titles, available=available,
                           issued=issued, recent=recent)

@app.route("/books")
def books():
    search = request.args.get("search", "").strip()
    with get_db() as conn:
        rows = conn.execute("""
            SELECT b.*,
              b.quantity - (SELECT COUNT(*) FROM issues i
                            WHERE i.book_id=b.id AND i.status='Issued') AS available
            FROM books b
            WHERE b.title LIKE ? OR b.author LIKE ? OR b.category LIKE ?
            ORDER BY b.title COLLATE NOCASE
        """, (f"%{search}%", f"%{search}%", f"%{search}%")).fetchall()
    return render_template("books.html", books=rows, search=search)

def validate_book_form():
    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    category = request.form.get("category", "").strip()
    try:
        quantity = int(request.form.get("quantity", ""))
        if quantity < 0:
            raise ValueError
    except ValueError:
        return None, "Quantity must be a whole number of zero or more."
    if not title or not author or not category:
        return None, "Please complete all fields."
    return (title, author, category, quantity), None

@app.route("/books/add", methods=["GET", "POST"])
def add_book():
    if request.method == "POST":
        data, error = validate_book_form()
        if error:
            flash(error, "error")
        else:
            with get_db() as conn:
                conn.execute("INSERT INTO books(title,author,category,quantity) VALUES(?,?,?,?)", data)
            flash("Book added successfully.", "success")
            return redirect(url_for("books"))
    return render_template("book_form.html", page_title="Add a book", book=None)

@app.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
def edit_book(book_id):
    with get_db() as conn:
        book = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
        if book is None:
            flash("Book not found.", "error")
            return redirect(url_for("books"))
        if request.method == "POST":
            data, error = validate_book_form()
            if error:
                flash(error, "error")
            else:
                currently_issued = conn.execute(
                    "SELECT COUNT(*) FROM issues WHERE book_id=? AND status='Issued'", (book_id,)
                ).fetchone()[0]
                if data[3] < currently_issued:
                    flash(f"Quantity cannot be less than the {currently_issued} currently issued copy/copies.", "error")
                else:
                    conn.execute("""UPDATE books SET title=?,author=?,category=?,quantity=? WHERE id=?""",
                                 (*data, book_id))
                    flash("Book updated successfully.", "success")
                    return redirect(url_for("books"))
    return render_template("book_form.html", page_title="Edit book", book=book)

@app.route("/books/<int:book_id>/delete", methods=["POST"])
def delete_book(book_id):
    with get_db() as conn:
        active = conn.execute(
            "SELECT COUNT(*) FROM issues WHERE book_id=? AND status='Issued'", (book_id,)
        ).fetchone()[0]
        if active:
            flash("This book has active issues. Return the copies before deleting it.", "error")
        else:
            conn.execute("DELETE FROM issues WHERE book_id=?", (book_id,))
            conn.execute("DELETE FROM books WHERE id=?", (book_id,))
            flash("Book deleted.", "success")
    return redirect(url_for("books"))

@app.route("/issues")
def issues():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT issues.*, books.title FROM issues
            JOIN books ON books.id=issues.book_id
            ORDER BY CASE WHEN status='Issued' THEN 0 ELSE 1 END, issues.id DESC
        """).fetchall()
        available_books = conn.execute("""
            SELECT b.id,b.title,b.quantity -
              (SELECT COUNT(*) FROM issues i WHERE i.book_id=b.id AND i.status='Issued') AS available
            FROM books b
            WHERE b.quantity > (SELECT COUNT(*) FROM issues i WHERE i.book_id=b.id AND i.status='Issued')
            ORDER BY b.title
        """).fetchall()
    return render_template("issues.html", issues=rows, available_books=available_books)

@app.route("/issues/add", methods=["POST"])
def add_issue():
    student = request.form.get("student_name", "").strip()
    try:
        book_id = int(request.form.get("book_id", ""))
    except ValueError:
        book_id = 0
    if not student or not book_id:
        flash("Enter a student name and select a book.", "error")
        return redirect(url_for("issues"))
    with get_db() as conn:
        book = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
        issued_count = conn.execute(
            "SELECT COUNT(*) FROM issues WHERE book_id=? AND status='Issued'", (book_id,)
        ).fetchone()[0]
        if not book or issued_count >= book["quantity"]:
            flash("That book is not currently available.", "error")
        else:
            conn.execute("INSERT INTO issues(book_id,student_name) VALUES(?,?)", (book_id, student))
            flash("Book issued successfully.", "success")
    return redirect(url_for("issues"))

@app.route("/issues/<int:issue_id>/return", methods=["POST"])
def return_issue(issue_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM issues WHERE id=?", (issue_id,)).fetchone()
        if row and row["status"] == "Issued":
            conn.execute("UPDATE issues SET status='Returned', return_date=date('now') WHERE id=?", (issue_id,))
            flash("Book marked as returned.", "success")
        else:
            flash("Issue record not found or already returned.", "error")
    return redirect(url_for("issues"))

@app.route("/about")
def about():
    return render_template("about.html")

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
