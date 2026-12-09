
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)

from profile_system import (
    get_profile_data,
    update_account,
    change_password
)

from leaderboard_system import (
    LEADERBOARD_METRICS,
    get_leaderboard
)

from challenge_system import (
    CHALLENGE_TYPES,
    init_challenges_tables,
    create_challenge,
    respond_to_challenge,
    cancel_challenge,
    get_user_challenges,
    refresh_challenges,
    update_challenge_progress
)

from friendships import (
    init_friendships_table,
    search_users,
    get_friends,
    get_incoming_requests,
    get_outgoing_requests,
    send_friend_request,
    accept_friend_request,
    decline_friend_request,
    cancel_friend_request,
    remove_friend
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from database import get_db_connection, init_db
from functools import wraps
from gamification import get_user_achievements
from analytics import get_user_analytics
from models import RecyclingSession
from web_scraper import get_saved_articles

from stations import (
    init_stations_table,
    get_recycling_points
)

import os
import sqlite3
import secrets
import hmac


app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY"
) or secrets.token_hex(32)

init_db()
init_stations_table()
init_friendships_table()
init_challenges_tables()


# RECYCLING CONSTANTS

DEPOSIT_PER_PACKAGE = 0.50
XP_PER_PACKAGE = 10
MAX_PACKAGES_PER_SESSION = 1000


# CSRF PROTECTION

@app.before_request
def csrf_protection():

    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)

    if request.method == "POST":

        token = request.form.get("csrf_token", "")

        if not hmac.compare_digest(
            token.encode("utf-8"),
            session["csrf_token"].encode("utf-8")
        ):
            return "Invalid security token.", 400


# LOGIN REQUIRED

def login_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:

            flash("Please log in first.", "error")

            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


# LEVEL SYSTEM

def get_level_info(xp):

    levels = [
        {
            "level": 1,
            "name": "Eco Beginner",
            "min_xp": 0,
            "icon": "seedling"
        },
        {
            "level": 2,
            "name": "Green Explorer",
            "min_xp": 500,
            "icon": "leaf"
        },
        {
            "level": 3,
            "name": "Eco Warrior",
            "min_xp": 1500,
            "icon": "tree"
        },
        {
            "level": 4,
            "name": "Recycling Master",
            "min_xp": 3000,
            "icon": "trophy"
        },
        {
            "level": 5,
            "name": "Planet Guardian",
            "min_xp": 5000,
            "icon": "earth-europe"
        }
    ]

    current = levels[0]
    next_level = levels[1]

    for index, level in enumerate(levels):

        if xp >= level["min_xp"]:

            current = level

            if index + 1 < len(levels):
                next_level = levels[index + 1]
            else:
                next_level = None

    if next_level:

        xp_in_level = xp - current["min_xp"]

        xp_range = (
            next_level["min_xp"] - current["min_xp"]
        )

        progress = round(
            xp_in_level / xp_range * 100
        )

        xp_remaining = next_level["min_xp"] - xp

    else:

        progress = 100
        xp_remaining = 0

    return {
        "current": current,
        "next": next_level,
        "progress": max(0, min(progress, 100)),
        "xp_remaining": xp_remaining
    }


# HOME

@app.route("/")
def home():

    return render_template("index.html")


# REGISTER

@app.route("/register", methods=["GET", "POST"])
def register():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        error = None

        if not 3 <= len(username) <= 30:

            error = "Username must contain 3-30 characters."

        elif "@" not in email or len(email) > 254:

            error = "Please enter a valid email address."

        elif not 8 <= len(password) <= 128:

            error = "Password must contain 8-128 characters."

        elif password != confirm_password:

            error = "Passwords do not match."

        if error is None:

            password_hash = generate_password_hash(
                password
            )

            conn = get_db_connection()

            try:

                conn.execute("""
                    INSERT INTO users
                    (username, email, password_hash)
                    VALUES (?, ?, ?)
                """, (
                    username,
                    email,
                    password_hash
                ))

                conn.commit()

            except sqlite3.IntegrityError as e:

                conn.rollback()
                
                print("REGISTRATION ERROR:", str(e))

                if "UNIQUE constraint failed" in str(e):

                    error = "Username or email already exists."

                else:

                    error = "Registration failed due to a database error."
            finally:

                conn.close()

            if error is None:

                flash(
                    "Account created successfully!",
                    "success"
                )

                return redirect(url_for("login"))

        flash(error, "error")

    return render_template("register.html")


# LOGIN

@app.route("/login", methods=["GET", "POST"])
def login():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        conn = get_db_connection()

        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(
            user["password_hash"], password
        ):

            session.clear()

            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["csrf_token"] = secrets.token_hex(32)

            flash("Welcome back!", "success")

            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


# LOGOUT

@app.route("/logout", methods=["POST"])
def logout():

    session.clear()

    return redirect(url_for("home"))


# DASHBOARD

@app.route("/dashboard")
@login_required
def dashboard():

    refresh_challenges()

    user_id = session["user_id"]

    conn = get_db_connection()

    user = conn.execute("""
        SELECT * FROM users
        WHERE id = ?
    """, (user_id,)).fetchone()

    if user is None:

        conn.close()
        session.clear()

        return redirect(url_for("login"))

    recent_sessions = conn.execute("""
        SELECT * FROM recycling_sessions
        WHERE user_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT 5
    """, (user_id,)).fetchall()

    conn.close()

    level_info = get_level_info(user["xp"])

    recovered_deposits = (
        user["total_recycled"] * DEPOSIT_PER_PACKAGE
    )

    analytics = get_user_analytics(user_id)

    achievement_data = get_user_achievements(user_id)

    return render_template(
        "dashboard.html",
        user=user,
        level_info=level_info,
        recovered_deposits=recovered_deposits,
        recent_sessions=recent_sessions,
        analytics=analytics,
        achievement_data=achievement_data
    )



# ==========================================
# RECYCLING
# ==========================================

@app.route("/recycling", methods=["GET", "POST"])
@login_required
def recycling():

    user_id = session["user_id"]

    conn = get_db_connection()

    user = conn.execute("""
        SELECT * FROM users
        WHERE id = ?
    """, (user_id,)).fetchone()

    if user is None:

        conn.close()
        session.clear()

        return redirect(url_for("login"))

    if request.method == "POST":

        # ==========================================
        # READ FORM DATA
        # ==========================================

        try:

            plastic = int(
                request.form.get("plastic", "")
            )

            glass = int(
                request.form.get("glass", "")
            )

            metal = int(
                request.form.get("metal", "")
            )

        except (ValueError, TypeError):

            conn.close()

            flash(
                "Please enter valid whole numbers.",
                "error"
            )

            return redirect(url_for("recycling"))


        # ==========================================
        # CREATE RECYCLING SESSION OBJECT (OOP)
        # ==========================================

        try:

            recycling_session = RecyclingSession(
                plastic,
                glass,
                metal
            )

        except ValueError as error:

            conn.close()

            flash(
                str(error),
                "error"
            )

            return redirect(url_for("recycling"))


        # ==========================================
        # CALCULATE RECYCLING REWARDS USING OOP
        # ==========================================

        total_packages = (
            recycling_session.total_packages
        )

        recovered_deposit = (
            recycling_session.calculate_deposit()
        )

        xp_earned = (
            recycling_session.calculate_xp()
        )


        # ==========================================
        # DATABASE TRANSACTION
        # ==========================================

        try:

            # Start atomic database transaction

            conn.execute("BEGIN IMMEDIATE")

            previous_user = conn.execute("""
                SELECT xp FROM users
                WHERE id = ?
            """, (user_id,)).fetchone()


            # Save recycling session

            cursor = conn.execute("""
                INSERT INTO recycling_sessions (
                    user_id,
                    plastic,
                    glass,
                    metal,
                    total_packages,
                    recovered_deposit,
                    xp_earned
                )

                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                user_id,
                recycling_session.plastic,
                recycling_session.glass,
                recycling_session.metal,
                total_packages,
                recovered_deposit,
                xp_earned
            ))

            session_id = cursor.lastrowid


            # Update user statistics

            conn.execute("""
                UPDATE users

                SET
                    xp = xp + ?,

                    total_recycled = total_recycled + ?

                WHERE id = ?
            """, (
                xp_earned,
                total_packages,
                user_id
            ))


            # Update active challenges

            update_challenge_progress(
                conn,
                user_id,
                session_id
            )


            # Get updated XP, including challenge rewards

            updated_user = conn.execute("""
                SELECT xp FROM users
                WHERE id = ?
            """, (user_id,)).fetchone()

            bonus_xp = (
                updated_user["xp"]
                - previous_user["xp"]
                - xp_earned
            )

            conn.commit()

        except Exception as error:

            conn.rollback()

            print("RECYCLING ERROR:", str(error))

            flash(
                "Could not save your recycling session.",
                "error"
            )

        else:

            # Check previous and current level

            old_level = get_level_info(
                previous_user["xp"]
            )["current"]

            new_level = get_level_info(
                updated_user["xp"]
            )["current"]


            # Recycling success message

            flash(
                f"Session saved! "
                f"You earned {xp_earned} XP "
                f"and recorded {recovered_deposit:.2f} RON "
                f"in recovered deposits.",
                "success"
            )


            # Challenge reward notification

            if bonus_xp > 0:

                flash(
                    f"Challenge reward! "
                    f"You earned an extra {bonus_xp} XP.",
                    "success"
                )


            # Level up notification

            if new_level["level"] > old_level["level"]:

                flash(
                    f"Congratulations! Level up! "
                    f"You are now a {new_level['name']}.",
                    "success"
                )

        finally:

            conn.close()

        return redirect(url_for("recycling"))


    # ==========================================
    # GET RECYCLING HISTORY
    # ==========================================

    recycling_sessions = conn.execute("""
        SELECT * FROM recycling_sessions

        WHERE user_id = ?

        ORDER BY created_at DESC, id DESC
    """, (user_id,)).fetchall()

    conn.close()

    return render_template(
        "recycling.html",

        user=user,

        recycling_sessions=recycling_sessions
    )


# MAP

@app.route("/map")
def recycling_map():

    stations = get_recycling_points()

    return render_template(
        "map.html",
        stations=stations
    )


# FRIENDS

@app.route("/friends")
@login_required
def friends():

    user_id = session["user_id"]

    search_term = request.args.get(
        "q", ""
    ).strip()[:30]

    search_results = search_users(
        user_id,
        search_term
    )

    friends_list = get_friends(user_id)

    incoming_requests = get_incoming_requests(
        user_id
    )

    outgoing_requests = get_outgoing_requests(
        user_id
    )

    # Add level information to every user

    user_groups = [
        search_results,
        friends_list,
        incoming_requests,
        outgoing_requests
    ]

    for group in user_groups:

        for person in group:

            level_info = get_level_info(
                person["xp"]
            )

            person["level"] = level_info["current"]

    return render_template(
        "friends.html",

        search_term=search_term,

        search_results=search_results,

        friends_list=friends_list,

        incoming_requests=incoming_requests,

        outgoing_requests=outgoing_requests
    )


# SEND FRIEND REQUEST

@app.route(
    "/friends/request/<int:receiver_id>",
    methods=["POST"]
)
@login_required
def friend_request(receiver_id):

    success, message = send_friend_request(
        session["user_id"],
        receiver_id
    )

    flash(
        message,
        "success" if success else "error"
    )

    return redirect(url_for("friends"))


# ACCEPT FRIEND REQUEST

@app.route(
    "/friends/accept/<int:friendship_id>",
    methods=["POST"]
)
@login_required
def friend_accept(friendship_id):

    success, message = accept_friend_request(
        session["user_id"],
        friendship_id
    )

    flash(
        message,
        "success" if success else "error"
    )

    return redirect(url_for("friends"))


# DECLINE FRIEND REQUEST

@app.route(
    "/friends/decline/<int:friendship_id>",
    methods=["POST"]
)
@login_required
def friend_decline(friendship_id):

    success, message = decline_friend_request(
        session["user_id"],
        friendship_id
    )

    flash(
        message,
        "success" if success else "error"
    )

    return redirect(url_for("friends"))


# CANCEL FRIEND REQUEST

@app.route(
    "/friends/cancel/<int:friendship_id>",
    methods=["POST"]
)
@login_required
def friend_cancel(friendship_id):

    success, message = cancel_friend_request(
        session["user_id"],
        friendship_id
    )

    flash(
        message,
        "success" if success else "error"
    )

    return redirect(url_for("friends"))


# REMOVE FRIEND

@app.route(
    "/friends/remove/<int:friendship_id>",
    methods=["POST"]
)
@login_required
def friend_remove(friendship_id):

    success, message = remove_friend(
        session["user_id"],
        friendship_id
    )

    flash(
        message,
        "success" if success else "error"
    )

    return redirect(url_for("friends"))


# CHALLENGES

@app.route("/challenges")
@login_required
def challenges():

    user_id = session["user_id"]

    refresh_challenges()

    challenges_list = get_user_challenges(user_id)

    friends_list = get_friends(user_id)

    selected_friend = request.args.get(
        "friend",
        type=int
    )

    active_challenges = [
        item for item in challenges_list
        if item["status"] == "active"
    ]

    pending_challenges = [
        item for item in challenges_list
        if item["status"] == "pending"
    ]

    completed_challenges = [
        item for item in challenges_list
        if item["status"] == "completed"
    ]

    cancelled_challenges = [
        item for item in challenges_list
        if item["status"] == "cancelled"
    ]

    invitations = [
        item for item in pending_challenges
        if item["my_invitation"] == "pending"
    ]

    total_wins = sum(
        item["my_winner"]
        for item in completed_challenges
    )

    return render_template(
        "challenges.html",

        friends_list=friends_list,

        selected_friend=selected_friend,

        challenge_types=CHALLENGE_TYPES,

        active_challenges=active_challenges,

        pending_challenges=pending_challenges,

        completed_challenges=completed_challenges,

        cancelled_challenges=cancelled_challenges,

        invitations=invitations,

        total_wins=total_wins
    )


# CREATE NEW CHALLENGE

@app.route("/challenges/create", methods=["POST"])
@login_required
def challenge_create():

    title = request.form.get(
        "title", ""
    ).strip()

    challenge_type = request.form.get(
        "challenge_type", ""
    )

    try:

        target = int(
            request.form.get("target", "0") or "0"
        )

        duration_days = int(
            request.form.get("duration_days", "")
        )

        friend_ids = [
            int(value)

            for value in request.form.getlist("friend_ids")
        ]

    except ValueError:

        flash("Invalid challenge information.", "error")

        return redirect(url_for("challenges"))

    success, message = create_challenge(
        session["user_id"],
        title,
        challenge_type,
        target,
        duration_days,
        friend_ids
    )

    flash(
        message,
        "success" if success else "error"
    )

    return redirect(url_for("challenges"))


# ACCEPT CHALLENGE

@app.route(
    "/challenges/accept/<int:challenge_id>",
    methods=["POST"]
)
@login_required
def challenge_accept(challenge_id):

    success, message = respond_to_challenge(
        session["user_id"],
        challenge_id,
        True
    )

    flash(
        message,
        "success" if success else "error"
    )

    return redirect(url_for("challenges"))


# DECLINE CHALLENGE

@app.route(
    "/challenges/decline/<int:challenge_id>",
    methods=["POST"]
)
@login_required
def challenge_decline(challenge_id):

    success, message = respond_to_challenge(
        session["user_id"],
        challenge_id,
        False
    )

    flash(
        message,
        "success" if success else "error"
    )

    return redirect(url_for("challenges"))


# CANCEL CHALLENGE

@app.route(
    "/challenges/cancel/<int:challenge_id>",
    methods=["POST"]
)
@login_required
def challenge_cancel(challenge_id):

    success, message = cancel_challenge(
        session["user_id"],
        challenge_id
    )

    flash(
        message,
        "success" if success else "error"
    )

    return redirect(url_for("challenges"))



# LEADERBOARD

@app.route("/leaderboard")
@login_required
def leaderboard():

    user_id = session["user_id"]

    metric = request.args.get(
        "metric", "xp"
    )

    period = request.args.get(
        "period", "all"
    )

    if metric not in LEADERBOARD_METRICS:

        metric = "xp"

    if period not in ("all", "weekly"):

        period = "all"

    # Process expired challenges and rewards

    refresh_challenges()

    # Get leaderboard data

    leaderboard_data = get_leaderboard(
        user_id,
        metric,
        period
    )

    if leaderboard_data["current_user"] is None:

        session.clear()

        return redirect(url_for("login"))

    # Add lifetime level information

    for person in leaderboard_data["entries"]:

        level_info = get_level_info(
            person["total_xp"]
        )

        person["level"] = level_info["current"]

    return render_template(

        "leaderboard.html",

        leaderboard_data=leaderboard_data,

        metrics=LEADERBOARD_METRICS
    )

# ACHIEVEMENTS

@app.route("/achievements")
@login_required
def achievements():

    achievement_data = get_user_achievements(
        session["user_id"]
    )

    return render_template(
        "achievements.html",
        achievement_data=achievement_data
    )


# PROFILE

@app.route("/profile")
@login_required
def profile():

    user_id = session["user_id"]

    refresh_challenges()

    profile_data = get_profile_data(user_id)

    if profile_data is None:

        session.clear()

        return redirect(url_for("login"))

    # Get current level

    level_info = get_level_info(
        profile_data["xp"]
    )

    profile_data["level"] = level_info["current"]

    # Calculate progress to next level

    thresholds = [
        0,
        500,
        1500,
        3000,
        5000
    ]

    current_xp = profile_data["xp"]

    current_threshold = max(
        value
        for value in thresholds
        if value <= current_xp
    )

    next_threshold = next(
        (
            value
            for value in thresholds
            if value > current_xp
        ),
        None
    )

    if next_threshold is not None:

        profile_data["next_threshold"] = next_threshold

        profile_data["xp_remaining"] = (
            next_threshold - current_xp
        )

        profile_data["level_progress"] = round(
            (
                current_xp - current_threshold
            )
            / (
                next_threshold - current_threshold
            )
            * 100,
            1
        )

    else:

        profile_data["next_threshold"] = None

        profile_data["xp_remaining"] = 0

        profile_data["level_progress"] = 100

    return render_template(
        "profile.html",

        profile_data=profile_data
    )


# UPDATE ACCOUNT INFORMATION

@app.route("/profile/update", methods=["POST"])
@login_required
def profile_update():

    user_id = session["user_id"]

    username = request.form.get(
        "username", ""
    )

    email = request.form.get(
        "email", ""
    )

    current_password = request.form.get(
        "current_password", ""
    )

    success, message = update_account(
        user_id,
        username,
        email,
        current_password
    )

    if success:

        session["username"] = username.strip()

        if "email" in session:

            session["email"] = email.strip().lower()

    flash(
        message,
        "success" if success else "error"
    )

    return redirect(
        url_for("profile") + "#accountSettings"
    )


# CHANGE PASSWORD

@app.route("/profile/password", methods=["POST"])
@login_required
def profile_password():

    user_id = session["user_id"]

    current_password = request.form.get(
        "current_password", ""
    )

    new_password = request.form.get(
        "new_password", ""
    )

    confirm_password = request.form.get(
        "confirm_password", ""
    )

    success, message = change_password(
        user_id,
        current_password,
        new_password,
        confirm_password
    )

    if success:

        session.clear()

        flash(
            "Password changed successfully. "
            "Please log in with your new password.",
            "success"
        )

        return redirect(url_for("login"))

    flash(message, "error")

    return redirect(
        url_for("profile") + "#passwordSettings"
    )
    

# ==========================================
# RECYCLING GUIDE
# ==========================================

@app.route("/recycling-guide")
@login_required
def recycling_guide():

    data = get_saved_articles()

    articles = data.get("articles", [])

    updated_at = data.get("updated_at")

    total_sections = sum(
        len(article.get("sections", []))
        for article in articles
    )

    return render_template(
        "recycling_guide.html",

        articles=articles,

        updated_at=updated_at,

        total_articles=len(articles),

        total_sections=total_sections
    )


if __name__ == "__main__":

    app.run(debug=True)
