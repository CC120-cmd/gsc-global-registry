import os
import datetime
from datetime import timedelta
from flask import Flask, render_template, request, redirect, session, flash, url_for, abort
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError

# ========================
# APP SETUP
# ========================
app = Flask(__name__, instance_relative_config=True)
os.makedirs(app.instance_path, exist_ok=True)

app.config["SECRET_KEY"] = "gsc-local-dev-2026-key"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(app.instance_path, "certificates.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.permanent_session_lifetime = timedelta(minutes=30)

# ========================
# ADMIN CREDENTIALS
# ========================
ADMIN_USER = "admin"
ADMIN_PASS = "GSC2026!"

db = SQLAlchemy(app)

# ========================
# DATABASE MODEL
# ========================
class Certificate(db.Model):
    __tablename__ = "certificate"
    id = db.Column(db.Integer, primary_key=True)
    cert_no = db.Column(db.String(50), unique=True, nullable=False)
    company = db.Column(db.String(200), nullable=False)
    standard = db.Column(db.String(100))
    country = db.Column(db.String(100))
    issue_date = db.Column(db.String(20))
    expiry_date = db.Column(db.String(20))
    status = db.Column(db.String(20), default="Valid")

# ========================
# GLOBAL CONTEXT
# ========================
@app.context_processor
def inject_now():
    return {"now": datetime.datetime.now()}

# ========================
# PUBLIC PAGES
# ========================
@app.route("/")
def home():
    # CHANGED: Updated to home.html to match your templates folder
    return render_template("home.html")

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/training")
def training():
    return render_template("training.html")

@app.route("/accreditation")
def accreditation():
    return render_template("accreditation.html")

# ========================
# CONTACT
# ========================
@app.route("/contact", methods=["GET", "POST"])
def contact():
    is_audit = request.args.get("type") == "audit"
    if request.method == "POST":
        flash("Thank you. Your request has been received.", "success")
        return redirect(url_for("home"))
    return render_template("contact.html", is_audit=is_audit)

# ========================
# CERTIFICATE VERIFY
# ========================
@app.route("/verify", methods=["GET", "POST"])
def verify():
    result = None
    query = request.args.get("cert_no") or (request.form.get("cert_no") if request.method == "POST" else None)
    if query:
        query = query.strip().upper()
        result = Certificate.query.filter(
            (Certificate.cert_no.ilike(query)) |
            (Certificate.company.ilike(f"%{query}%"))
        ).first()
        if not result:
            flash(f"No active record found for '{query}'.", "danger")
    return render_template("verify.html", result=result, query=query)

# ========================
# ADMIN LOGIN (FIXED)
# ========================
@app.route("/admin/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = (request.form.get("user") or request.form.get("username") or "").strip().lower()
        password = (request.form.get("pass") or request.form.get("password") or "").strip()

        if username == ADMIN_USER.lower() and password == ADMIN_PASS:
            session.permanent = True
            session["admin"] = True
            flash("Login successful.", "success")
            return redirect(url_for("admin"))

        flash("Invalid Administrative Credentials.", "danger")
    return render_template("login.html")

# ========================
# ADMIN DASHBOARD
# ========================
@app.route("/admin", methods=["GET", "POST"])
def admin():
    if "admin" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        new_cert = Certificate(
            cert_no=(request.form.get("cert_no") or "").upper().strip(),
            company=(request.form.get("company") or "").strip(),
            standard=request.form.get("standard"),
            country=request.form.get("country") or "Tanzania",
            issue_date=request.form.get("issue_date"),
            expiry_date=request.form.get("expiry_date"),
            status=request.form.get("status") or "Valid",
        )
        try:
            db.session.add(new_cert)
            db.session.commit()
            flash("Certificate added successfully.", "success")
        except IntegrityError:
            db.session.rollback()
            flash("Error: Certificate number already exists.", "danger")

    certs = Certificate.query.order_by(Certificate.id.desc()).all()
    return render_template("admin.html", certs=certs)

# ========================
# DELETE CERTIFICATE
# ========================
@app.route("/delete/<int:id>", methods=["POST"])
def delete_cert(id):
    if "admin" not in session:
        abort(403)
    cert = db.session.get(Certificate, id)
    if cert:
        db.session.delete(cert)
        db.session.commit()
        flash("Certificate deleted.", "success")
    return redirect(url_for("admin"))

# ========================
# LOGOUT
# ========================
@app.route("/logout")
def logout():
    session.pop("admin", None)
    flash("Logged out.", "info")
    return redirect(url_for("home"))

# ========================
# RUN SERVER
# ========================
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=5000, debug=True)