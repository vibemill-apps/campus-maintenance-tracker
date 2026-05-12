import os
from datetime import datetime, timezone

from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

# Configuration
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-in-prod")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///campus_tracker.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "static", "uploads")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB

# Ensure upload folder exists
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_authenticated(self):
        return True

    @property
    def is_active(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def get_id(self):
        return str(self.id)


class Report(db.Model):
    __tablename__ = "reports"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    building = db.Column(db.String(100), nullable=False)
    location_lat = db.Column(db.Float, nullable=True)
    location_lng = db.Column(db.Float, nullable=True)
    severity = db.Column(db.String(20), nullable=False, default="medium")  # low, medium, high, critical
    status = db.Column(db.String(20), nullable=False, default="reported")  # reported, in_progress, resolved, closed
    photo_filename = db.Column(db.String(200), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    user = db.relationship("User", backref=db.backref("reports", lazy=True))


# ---------------------------------------------------------------------------
# Login Manager
# ---------------------------------------------------------------------------

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    # Filters
    building = request.args.get("building", "")
    severity = request.args.get("severity", "")
    status = request.args.get("status", "")
    sort = request.args.get("sort", "newest")

    query = Report.query

    if building:
        query = query.filter(Report.building.ilike(f"%{building}%"))
    if severity:
        query = query.filter(Report.severity == severity)
    if status:
        query = query.filter(Report.status == status)

    if sort == "newest":
        query = query.order_by(Report.created_at.desc())
    elif sort == "oldest":
        query = query.order_by(Report.created_at.asc())
    elif sort == "severity":
        # custom ordering: critical, high, medium, low
        severity_order = db.case(
            (Report.severity == "critical", 0),
            (Report.severity == "high", 1),
            (Report.severity == "medium", 2),
            (Report.severity == "low", 3),
            else_=4
        )
        query = query.order_by(severity_order)

    reports = query.all()
    # Get distinct buildings for filter dropdown
    buildings = db.session.query(Report.building).distinct().order_by(Report.building).all()
    buildings = [b[0] for b in buildings]

    return render_template("index.html", reports=reports, buildings=buildings,
                           current_filters={"building": building, "severity": severity, "status": status, "sort": sort})


@app.route("/report/new", methods=["GET", "POST"])
@login_required
def new_report():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        building = request.form.get("building", "").strip()
        lat = request.form.get("lat", "")
        lng = request.form.get("lng", "")
        severity = request.form.get("severity", "medium")
        photo = request.files.get("photo")

        if not title or not building:
            flash("Title and building are required.", "danger")
            return render_template("report_form.html", report=None)

        photo_filename = None
        if photo and photo.filename:
            filename = secure_filename(photo.filename)
            # Add timestamp to avoid collisions
            name, ext = os.path.splitext(filename)
            filename = f"{name}_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}{ext}"
            photo.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
            photo_filename = filename

        report = Report(
            user_id=current_user.id,
            title=title,
            description=description,
            building=building,
            location_lat=float(lat) if lat else None,
            location_lng=float(lng) if lng else None,
            severity=severity,
            status="reported",
            photo_filename=photo_filename
        )
        db.session.add(report)
        db.session.commit()
        flash("Report submitted successfully!", "success")
        return redirect(url_for("index"))

    return render_template("report_form.html", report=None)


@app.route("/report/<int:id>/edit", methods=["GET", "POST"])
@login_required
def edit_report(id):
    report = db.session.get(Report, id)
    if not report:
        abort(404)
    if report.user_id != current_user.id:
        abort(403)

    if request.method == "POST":
        report.title = request.form.get("title", "").strip()
        report.description = request.form.get("description", "").strip()
        report.building = request.form.get("building", "").strip()
        lat = request.form.get("lat", "")
        lng = request.form.get("lng", "")
        report.severity = request.form.get("severity", "medium")
        photo = request.files.get("photo")

        if not report.title or not report.building:
            flash("Title and building are required.", "danger")
            return render_template("report_form.html", report=report)

        if photo and photo.filename:
            # Delete old photo if exists
            if report.photo_filename:
                old_path = os.path.join(app.config["UPLOAD_FOLDER"], report.photo_filename)
                if os.path.exists(old_path):
                    os.remove(old_path)
            filename = secure_filename(photo.filename)
            name, ext = os.path.splitext(filename)
            filename = f"{name}_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}{ext}"
            photo.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
            report.photo_filename = filename

        if lat:
            report.location_lat = float(lat)
        if lng:
            report.location_lng = float(lng)

        db.session.commit()
        flash("Report updated.", "success")
        return redirect(url_for("index"))

    return render_template("report_form.html", report=report)


@app.route("/report/<int:id>/delete", methods=["POST"])
@login_required
def delete_report(id):
    report = db.session.get(Report, id)
    if not report:
        abort(404)
    if report.user_id != current_user.id:
        abort(403)

    # Delete photo file if exists
    if report.photo_filename:
        path = os.path.join(app.config["UPLOAD_FOLDER"], report.photo_filename)
        if os.path.exists(path):
            os.remove(path)

    db.session.delete(report)
    db.session.commit()
    flash("Report deleted.", "info")
    return redirect(url_for("index"))


@app.route("/report/<int:id>/status", methods=["POST"])
@login_required
def update_status(id):
    report = db.session.get(Report, id)
    if not report:
        abort(404)
    # Allow any logged-in user to update status? For simplicity, only the report owner or admin? We'll allow any user to update status to simulate facilities team.
    # But we'll restrict to the owner for now. Change if needed.
    if report.user_id != current_user.id:
        abort(403)
    new_status = request.form.get("status", "")
    allowed_statuses = ["reported", "in_progress", "resolved", "closed"]
    if new_status not in allowed_statuses:
        flash("Invalid status.", "danger")
        return redirect(url_for("index"))
    report.status = new_status
    db.session.commit()
    flash(f"Status updated to {new_status}.", "success")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Auth Routes
# ---------------------------------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            flash("Logged in successfully.", "success")
            return redirect(url_for("index"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        if not username or not email or not password:
            flash("All fields are required.", "danger")
            return render_template("register.html")
        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("register.html")
        if User.query.filter_by(username=username).first():
            flash("Username already taken.", "danger")
            return render_template("register.html")
        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "danger")
            return render_template("register.html")

        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash("Account created. You can now log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out.", "info")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Initialize database
# ---------------------------------------------------------------------------

with app.app_context():
    db.create_all()

# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
