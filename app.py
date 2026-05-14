from flask import Flask, request, redirect, url_for, render_template_string, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = "change-me-in-production"
DB_PATH = Path("app.db")

ADMIN_EMAIL = "admin@triple-co.com"
ADMIN_PASSWORD = "Admin123!"  # change in production


def db_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = db_conn()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            must_change_password INTEGER NOT NULL DEFAULT 1
        )
        """
    )
    conn.commit()
    conn.close()


@app.before_request
def ensure_db():
    init_db()


@app.route("/")
def home():
    if "role" not in session:
        return redirect(url_for("login"))
    if session["role"] == "admin":
        return redirect(url_for("admin"))
    return redirect(url_for("dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if email == ADMIN_EMAIL and password == ADMIN_PASSWORD:
            session["email"] = email
            session["role"] = "admin"
            return redirect(url_for("admin"))

        conn = db_conn()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session["email"] = user["email"]
            session["role"] = user["role"]
            session["user_id"] = user["id"]
            if user["must_change_password"]:
                return redirect(url_for("change_password"))
            return redirect(url_for("dashboard"))

        flash("Invalid credentials")

    return render_template_string(T_LOGIN)


@app.route("/admin", methods=["GET", "POST"])
def admin():
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    if request.method == "POST":
        email = request.form["email"].strip().lower()
        temp_password = request.form["temp_password"]
        role = request.form.get("role", "user")

        conn = db_conn()
        try:
            conn.execute(
                "INSERT INTO users (email, password_hash, role, must_change_password) VALUES (?, ?, ?, 1)",
                (email, generate_password_hash(temp_password), role),
            )
            conn.commit()
            flash(f"User {email} created successfully")
        except sqlite3.IntegrityError:
            flash("User already exists")
        finally:
            conn.close()

    conn = db_conn()
    users = conn.execute("SELECT id, email, role, must_change_password FROM users ORDER BY id").fetchall()
    conn.close()
    return render_template_string(T_ADMIN, users=users)


@app.route("/dashboard")
def dashboard():
    if "email" not in session:
        return redirect(url_for("login"))
    return render_template_string(T_DASHBOARD)


@app.route("/change-password", methods=["GET", "POST"])
def change_password():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        new_password = request.form["new_password"]
        conn = db_conn()
        conn.execute(
            "UPDATE users SET password_hash = ?, must_change_password = 0 WHERE id = ?",
            (generate_password_hash(new_password), session["user_id"]),
        )
        conn.commit()
        conn.close()
        flash("Password updated successfully")
        return redirect(url_for("dashboard"))

    return render_template_string(T_CHANGE)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


T_BASE = """
<!doctype html><html><head><meta charset='utf-8'><title>ERP Starter</title>
<style>body{font-family:Arial;max-width:760px;margin:2rem auto;padding:0 1rem}input,select{padding:.5rem;margin:.2rem 0;width:100%}button{padding:.6rem 1rem}.card{border:1px solid #ddd;padding:1rem;border-radius:8px;margin:1rem 0}</style>
</head><body>
<h2>ERP Starter (10-user onboarding)</h2>
{% with messages = get_flashed_messages() %}{% if messages %}<ul>{% for m in messages %}<li>{{m}}</li>{% endfor %}</ul>{% endif %}{% endwith %}
%s
</body></html>
"""
T_LOGIN = T_BASE % """
<div class='card'><h3>Login</h3><form method='post'>
<label>Email</label><input name='email' required>
<label>Password</label><input name='password' type='password' required>
<button type='submit'>Login</button></form></div>
<p>Admin demo: admin@triple-co.com / Admin123!</p>
"""
T_ADMIN = T_BASE % """
<div class='card'><h3>Create User</h3><form method='post'>
<label>User Email</label><input name='email' required>
<label>Temporary Password</label><input name='temp_password' type='password' required>
<label>Role</label><select name='role'><option value='user'>User</option><option value='manager'>Manager</option></select>
<button type='submit'>Create</button></form></div>
<div class='card'><h3>Users</h3><ul>{% for u in users %}<li>{{u['email']}} | {{u['role']}} | must_change={{u['must_change_password']}}</li>{% endfor %}</ul></div>
<a href='/logout'>Logout</a>
"""
T_DASHBOARD = T_BASE % """
<div class='card'><h3>Dashboard</h3><p>Welcome, {{session['email']}}.</p><p>This is a starter ERP user portal.</p></div>
<a href='/logout'>Logout</a>
"""
T_CHANGE = T_BASE % """
<div class='card'><h3>Change Password</h3><form method='post'>
<label>New Password</label><input name='new_password' type='password' required>
<button type='submit'>Update</button></form></div>
"""


if __name__ == "__main__":
    app.run(debug=True)
