import os
from datetime import datetime
from functools import wraps

import click
from dotenv import load_dotenv
from flask import (
    Flask, render_template, redirect, url_for, flash, request,
    abort
)
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user,
    login_required, current_user
)
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect
from sqlalchemy import or_, and_
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-only-change-me")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL",
    "mysql+pymysql://root:password@localhost/skillbridge"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message_category = "info"
csrf = CSRFProtect(app)


# ----------------------------- DATABASE MODELS -----------------------------

class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    department = db.Column(db.String(100), default="")
    college = db.Column(db.String(150), default="")
    bio = db.Column(db.Text, default="")
    role = db.Column(db.String(20), default="student", nullable=False)
    is_active_account = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    offered = db.relationship("UserSkill", foreign_keys="UserSkill.user_id",
                              back_populates="user", cascade="all, delete-orphan")
    sent_requests = db.relationship("ExchangeRequest", foreign_keys="ExchangeRequest.sender_id",
                                    back_populates="sender")
    received_requests = db.relationship("ExchangeRequest", foreign_keys="ExchangeRequest.receiver_id",
                                         back_populates="receiver")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Skill(db.Model):
    __tablename__ = "skills"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False, index=True)
    category = db.Column(db.String(80), default="Other")
    description = db.Column(db.String(255), default="")


class UserSkill(db.Model):
    __tablename__ = "user_skills"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id"), nullable=False)
    skill_type = db.Column(db.String(10), nullable=False)  # teach / learn
    level = db.Column(db.String(30), default="Beginner")
    user = db.relationship("User", back_populates="offered")
    skill = db.relationship("Skill")
    __table_args__ = (
        db.UniqueConstraint("user_id", "skill_id", "skill_type", name="uq_user_skill_type"),
    )


class ExchangeRequest(db.Model):
    __tablename__ = "exchange_requests"
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    teach_skill_id = db.Column(db.Integer, db.ForeignKey("skills.id"), nullable=False)
    learn_skill_id = db.Column(db.Integer, db.ForeignKey("skills.id"), nullable=False)
    message = db.Column(db.String(500), default="")
    status = db.Column(db.String(20), default="pending", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    sender = db.relationship("User", foreign_keys=[sender_id], back_populates="sent_requests")
    receiver = db.relationship("User", foreign_keys=[receiver_id], back_populates="received_requests")
    teach_skill = db.relationship("Skill", foreign_keys=[teach_skill_id])
    learn_skill = db.relationship("Skill", foreign_keys=[learn_skill_id])


class ChatMessage(db.Model):
    __tablename__ = "messages"
    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey("exchange_requests.id"), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    body = db.Column(db.String(2000), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    request = db.relationship("ExchangeRequest")
    sender = db.relationship("User")


class LearningSession(db.Model):
    __tablename__ = "learning_sessions"
    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey("exchange_requests.id"), nullable=False)
    scheduled_at = db.Column(db.DateTime, nullable=False)
    mode = db.Column(db.String(20), default="Online")
    meeting_note = db.Column(db.String(300), default="")
    status = db.Column(db.String(20), default="scheduled")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    request = db.relationship("ExchangeRequest")


class Review(db.Model):
    __tablename__ = "reviews"
    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey("exchange_requests.id"), nullable=False)
    reviewer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    reviewed_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    feedback = db.Column(db.String(500), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    request = db.relationship("ExchangeRequest")
    reviewer = db.relationship("User", foreign_keys=[reviewer_id])
    reviewed = db.relationship("User", foreign_keys=[reviewed_id])
    __table_args__ = (db.UniqueConstraint("request_id", "reviewer_id", name="uq_review_per_request"),)


class Notification(db.Model):
    __tablename__ = "notifications"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    message = db.Column(db.String(255), nullable=False)
    link = db.Column(db.String(255), default="/dashboard")
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship("User")


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# -------------------------------- HELPERS ---------------------------------

def notify(user_id, message, link="/dashboard"):
    db.session.add(Notification(user_id=user_id, message=message, link=link))


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def accepted_request_for_user(request_id):
    exchange = db.session.get(ExchangeRequest, request_id)
    if not exchange or exchange.status != "accepted":
        abort(404)
    if current_user.id not in (exchange.sender_id, exchange.receiver_id):
        abort(403)
    return exchange


@app.context_processor
def inject_notifications():
    if current_user.is_authenticated:
        unread = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    else:
        unread = 0
    return {"unread_notifications": unread}


# -------------------------------- ROUTES ----------------------------------

@app.route("/")
def index():
    popular = Skill.query.order_by(Skill.name).limit(8).all()
    return render_template("index.html", popular=popular)


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        college = request.form.get("college", "").strip()
        department = request.form.get("department", "").strip()
        if not name or not email or len(password) < 8:
            flash("Enter your name, valid email and a password of at least 8 characters.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "warning")
        else:
            user = User(name=name, email=email, college=college, department=department)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Welcome to SkillBridge! Complete your profile and add your skills.", "success")
            return redirect(url_for("profile"))
    return render_template("auth.html", mode="register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.is_active_account and user.check_password(password):
            login_user(user)
            return redirect(url_for("admin_dashboard" if user.role == "admin" else "dashboard"))
        flash("Email or password is incorrect, or the account is disabled.", "danger")
    return render_template("auth.html", mode="login")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    offered = UserSkill.query.filter_by(user_id=current_user.id, skill_type="teach").all()
    wanted = UserSkill.query.filter_by(user_id=current_user.id, skill_type="learn").all()
    incoming = ExchangeRequest.query.filter_by(receiver_id=current_user.id, status="pending").order_by(
        ExchangeRequest.created_at.desc()).all()
    outgoing = ExchangeRequest.query.filter_by(sender_id=current_user.id).order_by(
        ExchangeRequest.created_at.desc()).limit(5).all()
    sessions = LearningSession.query.join(ExchangeRequest).filter(
        and_(ExchangeRequest.status == "accepted",
             or_(ExchangeRequest.sender_id == current_user.id,
                 ExchangeRequest.receiver_id == current_user.id))
    ).order_by(LearningSession.scheduled_at.asc()).limit(5).all()
    return render_template("dashboard.html", offered=offered, wanted=wanted,
                           incoming=incoming, outgoing=outgoing, sessions=sessions)


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        current_user.name = request.form.get("name", "").strip()[:100]
        current_user.college = request.form.get("college", "").strip()[:150]
        current_user.department = request.form.get("department", "").strip()[:100]
        current_user.bio = request.form.get("bio", "").strip()[:1500]
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("profile"))
    return render_template("profile.html")


@app.route("/skills")
@login_required
def skills():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    query = Skill.query
    if q:
        query = query.filter(Skill.name.ilike(f"%{q}%"))
    if category:
        query = query.filter_by(category=category)
    all_skills = query.order_by(Skill.category, Skill.name).all()
    categories = [row[0] for row in db.session.query(Skill.category).distinct().order_by(Skill.category).all()]
    return render_template("skills.html", skills=all_skills, categories=categories, q=q, category=category)


@app.route("/my-skills", methods=["GET", "POST"])
@login_required
def my_skills():
    if request.method == "POST":
        skill_id = request.form.get("skill_id", type=int)
        skill_type = request.form.get("skill_type", "")
        level = request.form.get("level", "Beginner")
        skill = db.session.get(Skill, skill_id) if skill_id else None
        if not skill or skill_type not in ("teach", "learn"):
            flash("Choose a valid skill and skill type.", "danger")
        elif UserSkill.query.filter_by(user_id=current_user.id, skill_id=skill.id, skill_type=skill_type).first():
            flash("That skill is already in your list.", "warning")
        else:
            db.session.add(UserSkill(user_id=current_user.id, skill_id=skill.id,
                                     skill_type=skill_type, level=level))
            db.session.commit()
            flash("Skill added to your profile.", "success")
        return redirect(url_for("my_skills"))
    mine = UserSkill.query.filter_by(user_id=current_user.id).all()
    all_skills = Skill.query.order_by(Skill.name).all()
    return render_template("my_skills.html", mine=mine, skills=all_skills)


@app.route("/my-skills/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_my_skill(item_id):
    item = db.session.get(UserSkill, item_id)
    if not item or item.user_id != current_user.id:
        abort(404)
    db.session.delete(item)
    db.session.commit()
    flash("Skill removed.", "info")
    return redirect(url_for("my_skills"))


@app.route("/discover")
@login_required
def discover():
    teach_ids = [x.skill_id for x in UserSkill.query.filter_by(user_id=current_user.id, skill_type="teach").all()]
    learn_ids = [x.skill_id for x in UserSkill.query.filter_by(user_id=current_user.id, skill_type="learn").all()]
    candidates = User.query.filter(User.id != current_user.id, User.is_active_account.is_(True)).all()
    results = []
    for person in candidates:
        person_teaches = UserSkill.query.filter_by(user_id=person.id, skill_type="teach").all()
        person_learns = UserSkill.query.filter_by(user_id=person.id, skill_type="learn").all()
        mutual_teach = [x for x in person_teaches if x.skill_id in learn_ids]
        mutual_learn = [x for x in person_learns if x.skill_id in teach_ids]
        score = (len(mutual_teach) + len(mutual_learn))
        if score:
            results.append({"user": person, "score": min(100, score * 25),
                            "teaches": mutual_teach, "learns": mutual_learn})
    results.sort(key=lambda x: (x["score"], x["user"].name), reverse=True)
    return render_template("discover.html", results=results)


@app.route("/users/<int:user_id>")
@login_required
def user_detail(user_id):
    person = db.session.get(User, user_id)
    if not person or person.id == current_user.id or not person.is_active_account:
        abort(404)
    teach = UserSkill.query.filter_by(user_id=person.id, skill_type="teach").all()
    learn = UserSkill.query.filter_by(user_id=person.id, skill_type="learn").all()
    return render_template("user_detail.html", person=person, teach=teach, learn=learn)


@app.route("/requests/new/<int:user_id>", methods=["GET", "POST"])
@login_required
def new_request(user_id):
    receiver = db.session.get(User, user_id)
    if not receiver or receiver.id == current_user.id or not receiver.is_active_account:
        abort(404)
    my_teach = UserSkill.query.filter_by(user_id=current_user.id, skill_type="teach").all()
    my_learn = UserSkill.query.filter_by(user_id=current_user.id, skill_type="learn").all()
    their_teach = UserSkill.query.filter_by(user_id=receiver.id, skill_type="teach").all()
    their_learn = UserSkill.query.filter_by(user_id=receiver.id, skill_type="learn").all()
    pairs = [(a, b) for a in my_teach for b in their_teach
             if a.skill_id in [x.skill_id for x in their_learn]
             and b.skill_id in [x.skill_id for x in my_learn]]
    if request.method == "POST":
        teach_id = request.form.get("teach_skill_id", type=int)
        learn_id = request.form.get("learn_skill_id", type=int)
        message = request.form.get("message", "").strip()[:500]
        valid = any(a.skill_id == teach_id and b.skill_id == learn_id for a, b in pairs)
        existing = ExchangeRequest.query.filter(
            ExchangeRequest.sender_id == current_user.id,
            ExchangeRequest.receiver_id == receiver.id,
            ExchangeRequest.status.in_(["pending", "accepted"])
        ).first()
        if not valid:
            flash("Select a valid matching skill pair.", "danger")
        elif existing:
            flash("You already have an active request with this student.", "warning")
        else:
            exchange = ExchangeRequest(sender_id=current_user.id, receiver_id=receiver.id,
                                       teach_skill_id=teach_id, learn_skill_id=learn_id,
                                       message=message)
            db.session.add(exchange)
            db.session.flush()
            notify(receiver.id, f"{current_user.name} sent you a skill exchange request.",
                   url_for("dashboard"))
            db.session.commit()
            flash("Exchange request sent.", "success")
            return redirect(url_for("dashboard"))
    return render_template("new_request.html", receiver=receiver, pairs=pairs)


@app.route("/requests/<int:request_id>/<action>", methods=["POST"])
@login_required
def update_request(request_id, action):
    exchange = db.session.get(ExchangeRequest, request_id)
    if not exchange or exchange.receiver_id != current_user.id:
        abort(404)
    if exchange.status != "pending" or action not in ("accept", "reject"):
        abort(400)
    exchange.status = "accepted" if action == "accept" else "rejected"
    notify(exchange.sender_id, f"Your exchange request was {exchange.status}.", url_for("dashboard"))
    db.session.commit()
    flash(f"Request {exchange.status}.", "success")
    return redirect(url_for("dashboard"))


@app.route("/chat/<int:request_id>", methods=["GET", "POST"])
@login_required
def chat(request_id):
    exchange = accepted_request_for_user(request_id)
    if request.method == "POST":
        body = request.form.get("body", "").strip()
        if body:
            db.session.add(ChatMessage(request_id=request_id, sender_id=current_user.id, body=body[:2000]))
            db.session.commit()
        return redirect(url_for("chat", request_id=request_id))
    messages = ChatMessage.query.filter_by(request_id=request_id).order_by(ChatMessage.created_at.asc()).all()
    partner = exchange.receiver if exchange.sender_id == current_user.id else exchange.sender
    return render_template("chat.html", exchange=exchange, messages=messages, partner=partner)


@app.route("/sessions/<int:request_id>", methods=["GET", "POST"])
@login_required
def sessions(request_id):
    exchange = accepted_request_for_user(request_id)
    if request.method == "POST":
        date_text = request.form.get("scheduled_at", "")
        mode = request.form.get("mode", "Online")
        note = request.form.get("meeting_note", "").strip()[:300]
        try:
            scheduled = datetime.strptime(date_text, "%Y-%m-%dT%H:%M")
            if scheduled <= datetime.now():
                raise ValueError
            if mode not in ("Online", "In person"):
                raise ValueError
            session = LearningSession(request_id=request_id, scheduled_at=scheduled,
                                      mode=mode, meeting_note=note)
            db.session.add(session)
            other_id = exchange.receiver_id if current_user.id == exchange.sender_id else exchange.sender_id
            notify(other_id, f"{current_user.name} scheduled a learning session.", url_for("dashboard"))
            db.session.commit()
            flash("Learning session scheduled.", "success")
            return redirect(url_for("dashboard"))
        except ValueError:
            flash("Choose a future date and time, and a valid session mode.", "danger")
    existing = LearningSession.query.filter_by(request_id=request_id).order_by(
        LearningSession.scheduled_at.asc()).all()
    return render_template("sessions.html", exchange=exchange, sessions=existing)


@app.route("/reviews/<int:request_id>", methods=["GET", "POST"])
@login_required
def review(request_id):
    exchange = accepted_request_for_user(request_id)
    if Review.query.filter_by(request_id=request_id, reviewer_id=current_user.id).first():
        flash("You have already reviewed this exchange.", "info")
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        rating = request.form.get("rating", type=int)
        feedback = request.form.get("feedback", "").strip()[:500]
        if rating not in range(1, 6):
            flash("Select a rating from 1 to 5.", "danger")
        else:
            other_id = exchange.receiver_id if current_user.id == exchange.sender_id else exchange.sender_id
            db.session.add(Review(request_id=request_id, reviewer_id=current_user.id,
                                  reviewed_id=other_id, rating=rating, feedback=feedback))
            notify(other_id, f"{current_user.name} left feedback for your skill exchange.")
            db.session.commit()
            flash("Thank you for your feedback.", "success")
            return redirect(url_for("dashboard"))
    return render_template("review.html", exchange=exchange)


@app.route("/notifications")
@login_required
def notifications():
    items = Notification.query.filter_by(user_id=current_user.id).order_by(
        Notification.created_at.desc()).limit(100).all()
    for item in items:
        item.is_read = True
    db.session.commit()
    return render_template("notifications.html", items=items)


@app.route("/admin")
@admin_required
def admin_dashboard():
    return render_template("admin.html",
        users=User.query.order_by(User.created_at.desc()).all(),
        skills=Skill.query.order_by(Skill.name).all(),
        requests=ExchangeRequest.query.order_by(ExchangeRequest.created_at.desc()).limit(30).all(),
        user_count=User.query.count(),
        request_count=ExchangeRequest.query.count(),
        session_count=LearningSession.query.count())


@app.route("/admin/skills", methods=["POST"])
@admin_required
def admin_add_skill():
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "Other").strip()
    if not name:
        flash("Skill name is required.", "danger")
    elif Skill.query.filter(Skill.name.ilike(name)).first():
        flash("That skill already exists.", "warning")
    else:
        db.session.add(Skill(name=name[:80], category=category[:80]))
        db.session.commit()
        flash("Skill added.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/users/<int:user_id>/toggle", methods=["POST"])
@admin_required
def admin_toggle_user(user_id):
    user = db.session.get(User, user_id)
    if not user or user.id == current_user.id:
        abort(404)
    user.is_active_account = not user.is_active_account
    db.session.commit()
    flash("User account status updated.", "success")
    return redirect(url_for("admin_dashboard"))


@app.errorhandler(403)
def forbidden(_error):
    return render_template("error.html", code=403, message="You do not have permission to access this page."), 403


@app.errorhandler(404)
def not_found(_error):
    return render_template("error.html", code=404, message="The page or record could not be found."), 404


@app.cli.command("init-db")
def init_db():
    """Create all database tables."""
    db.create_all()
    click.echo("Database tables created.")


@app.cli.command("seed")
def seed():
    """Add sample skills and create an admin account if missing."""
    defaults = [
        ("HTML", "Web Development"), ("CSS", "Web Development"),
        ("JavaScript", "Web Development"), ("Python", "Programming"),
        ("Java", "Programming"), ("C Programming", "Programming"),
        ("MySQL", "Database"), ("MongoDB", "Database"),
        ("Photoshop", "Design"), ("UI/UX Design", "Design"),
        ("Video Editing", "Media"), ("Excel", "Productivity"),
        ("Public Speaking", "Communication"), ("Photography", "Creative")
    ]
    for name, category in defaults:
        if not Skill.query.filter_by(name=name).first():
            db.session.add(Skill(name=name, category=category))
    admin_email = os.getenv("ADMIN_EMAIL", "admin@skillbridge.local")
    admin_password = os.getenv("ADMIN_PASSWORD", "ChangeMe123!")
    admin = User.query.filter_by(email=admin_email).first()
    if not admin:
        admin = User(name="SkillBridge Admin", email=admin_email, role="admin")
        admin.set_password(admin_password)
        db.session.add(admin)
    db.session.commit()
    click.echo(f"Seed complete. Admin email: {admin_email}")
    click.echo("Change the default admin password immediately after first login.")


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1")
