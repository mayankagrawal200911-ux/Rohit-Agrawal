
import os
import sqlite3
import secrets

from pathlib import Path
from functools import wraps

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    send_from_directory
)

from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename


# =====================================
# CONFIGURATION
# =====================================

ROOT = Path(__file__).resolve().parent

DATA_DIR = Path(os.environ.get("DATA_DIR", str(ROOT)))
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB = DATA_DIR / "shop.db"

UPLOADS = DATA_DIR / "uploads"
UPLOADS.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    secrets.token_hex(32)
)

app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

ALLOWED = {"png", "jpg", "jpeg", "webp"}


# =====================================
# DATABASE
# =====================================

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init_db():

    with db() as con:

        con.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                price TEXT DEFAULT '',
                image TEXT DEFAULT '',
                visible INTEGER DEFAULT 1
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS photos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                caption TEXT DEFAULT '',
                image TEXT NOT NULL,
                visible INTEGER DEFAULT 1
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)

        defaults = {
            "shop_name": "Sandeep Traders",
            "owner": "Rohit Agrawal",
            "phone": "6268785929",
            "address": "Devbhog, Chhattisgarh",
            "about": "Since 2007, Sandeep Traders has been serving farmers in Devbhog and the surrounding area with a commitment to dependable agricultural support. We believe that when farmers prosper, our community prospers. किसान की मेहनत और खुशहाली ही हमारी सबसे बड़ी खुशी है। बेहतर खेती, बेहतर उपज और किसान का भरोसा — यही हमारा संकल्प है।"
        }

        for k, v in defaults.items():

            con.execute(
                "INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)",
                (k, v)
            )

        if not con.execute(
            "SELECT id FROM admins LIMIT 1"
        ).fetchone():

            username = os.environ.get("ADMIN_USERNAME", "admin")
            password = os.environ.get("ADMIN_PASSWORD", "MAYANK")

            if not os.environ.get("ADMIN_PASSWORD"):
                print(
                    "IMPORTANT: Change the initial admin password "
                    "after first login."
                )

            con.execute(
                "INSERT INTO admins(username,password_hash) VALUES(?,?)",
                (username, generate_password_hash(password))
            )


init_db()


# =====================================
# SETTINGS
# =====================================

def settings():

    with db() as con:

        return {
            r["key"]: r["value"]
            for r in con.execute("SELECT * FROM settings")
        }


# =====================================
# ADMIN AUTHENTICATION
# =====================================

def admin_required(fn):

    @wraps(fn)
    def wrapped(*args, **kwargs):

        if not session.get("admin_id"):
            return redirect(url_for("login"))

        return fn(*args, **kwargs)

    return wrapped


# =====================================
# IMAGE UPLOAD
# =====================================

def save_image(file):

    if not file or not file.filename:
        return ""

    ext = (
        file.filename.rsplit(".", 1)[-1].lower()
        if "." in file.filename else ""
    )

    if ext not in ALLOWED:
        raise ValueError(
            "Please upload JPG, PNG or WEBP images only."
        )

    name = secure_filename(
        secrets.token_hex(12) + "." + ext
    )

    file.save(UPLOADS / name)

    return name


# =====================================
# IMAGE DISPLAY ROUTE
# =====================================

@app.route("/uploads/<path:filename>", endpoint="uploaded_file")
def uploaded_file(filename):

    return send_from_directory(
        UPLOADS,
        filename
    )


# =====================================
# HOME PAGE
# =====================================

@app.route("/")
def home():

    with db() as con:

        products = con.execute("""
            SELECT * FROM products
            WHERE visible=1
            ORDER BY id DESC
        """).fetchall()

        photos = con.execute("""
            SELECT * FROM photos
            WHERE visible=1
            ORDER BY id DESC
        """).fetchall()

    return render_template(
        "home.html",
        s=settings(),
        products=products,
        photos=photos
    )


# =====================================
# ADMIN LOGIN
# =====================================

@app.route("/admin/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        with db() as con:

            row = con.execute(
                "SELECT * FROM admins WHERE username=?",
                (request.form["username"],)
            ).fetchone()

        if row and check_password_hash(
            row["password_hash"],
            request.form["password"]
        ):

            session.clear()
            session["admin_id"] = row["id"]

            return redirect(url_for("dashboard"))

        flash("Incorrect username or password.")

    return render_template(
        "login.html",
        s=settings()
    )


# =====================================
# ADMIN LOGOUT
# =====================================

@app.route("/admin/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))


# =====================================
# ADMIN DASHBOARD
# =====================================

@app.route("/admin")
@admin_required
def dashboard():

    with db() as con:

        products = con.execute("""
            SELECT * FROM products
            ORDER BY id DESC
        """).fetchall()

        photos = con.execute("""
            SELECT * FROM photos
            ORDER BY id DESC
        """).fetchall()

    return render_template(
        "admin.html",
        s=settings(),
        products=products,
        photos=photos
    )


# =====================================
# ADD PRODUCT
# =====================================

@app.route("/admin/product", methods=["POST"])
@admin_required
def add_product():

    name = request.form.get("name", "").strip()

    if not name:
        flash("Product name is required.")
        return redirect(url_for("dashboard"))

    try:

        image = save_image(
            request.files.get("image")
        )

    except ValueError as e:

        flash(str(e))
        return redirect(url_for("dashboard"))

    with db() as con:

        con.execute("""
            INSERT INTO products
            (name, description, price, image)
            VALUES (?, ?, ?, ?)
        """, (
            name,
            request.form.get("description", ""),
            request.form.get("price", ""),
            image
        ))

    flash("Catalogue entry added.")

    return redirect(url_for("dashboard"))


# =====================================
# DELETE PRODUCT
# =====================================

@app.route("/admin/product/<int:item_id>/delete", methods=["POST"])
@admin_required
def delete_product(item_id):

    with db() as con:

        row = con.execute(
            "SELECT image FROM products WHERE id=?",
            (item_id,)
        ).fetchone()

        con.execute(
            "DELETE FROM products WHERE id=?",
            (item_id,)
        )

    if row and row["image"]:

        try:
            (UPLOADS / row["image"]).unlink(missing_ok=True)
        except OSError:
            pass

    flash("Catalogue entry deleted.")

    return redirect(url_for("dashboard"))


# =====================================
# ADD SHOP PHOTO
# =====================================

@app.route("/admin/photo", methods=["POST"])
@admin_required
def add_photo():

    try:

        image = save_image(
            request.files.get("image")
        )

    except ValueError as e:

        flash(str(e))
        return redirect(url_for("dashboard"))

    if not image:

        flash("Choose a photo first.")
        return redirect(url_for("dashboard"))

    with db() as con:

        con.execute("""
            INSERT INTO photos(caption, image)
            VALUES (?, ?)
        """, (
            request.form.get("caption", ""),
            image
        ))

    flash("Shop photo added.")

    return redirect(url_for("dashboard"))


# =====================================
# DELETE SHOP PHOTO
# =====================================

@app.route("/admin/photo/<int:photo_id>/delete", methods=["POST"])
@admin_required
def delete_photo(photo_id):

    with db() as con:

        row = con.execute(
            "SELECT image FROM photos WHERE id=?",
            (photo_id,)
        ).fetchone()

        con.execute(
            "DELETE FROM photos WHERE id=?",
            (photo_id,)
        )

    if row and row["image"]:

        try:
            (UPLOADS / row["image"]).unlink(missing_ok=True)
        except OSError:
            pass

    flash("Shop photo deleted.")

    return redirect(url_for("dashboard"))


# =====================================
# UPDATE SHOP SETTINGS
# =====================================

@app.route("/admin/settings", methods=["POST"])
@admin_required
def update_settings():

    with db() as con:

        for key in (
            "shop_name",
            "owner",
            "phone",
            "address",
            "about"
        ):

            con.execute("""
                INSERT INTO settings(key, value)
                VALUES (?, ?)
                ON CONFLICT(key)
                DO UPDATE SET value=excluded.value
            """, (
                key,
                request.form.get(key, "").strip()
            ))

    flash("Shop details updated.")

    return redirect(url_for("dashboard"))


# =====================================
# CHANGE ADMIN PASSWORD
# =====================================

@app.route("/admin/password", methods=["POST"])
@admin_required
def change_password():

    old = request.form.get("old_password", "")
    new = request.form.get("new_password", "")

    with db() as con:

        row = con.execute(
            "SELECT * FROM admins WHERE id=?",
            (session["admin_id"],)
        ).fetchone()

        if (
            not row
            or not check_password_hash(row["password_hash"], old)
            or len(new) < 10
        ):

            flash(
                "Old password incorrect or new password "
                "is shorter than 10 characters."
            )

        else:

            con.execute(
                "UPDATE admins SET password_hash=? WHERE id=?",
                (
                    generate_password_hash(new),
                    session["admin_id"]
                )
            )

            flash("Admin password changed.")

    return redirect(url_for("dashboard"))


# =====================================
# APPLICATION START
# =====================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
