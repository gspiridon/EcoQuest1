
import re
import sqlite3

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from database import get_db_connection


# GET PROFILE INFORMATION

def get_profile_data(user_id):

    conn = get_db_connection()

    try:

        user = conn.execute("""
            SELECT
                id,
                username,
                email,
                xp,
                total_recycled,
                created_at

            FROM users

            WHERE id = ?
        """, (user_id,)).fetchone()

        if user is None:
            return None

        recycling = conn.execute("""
            SELECT

                COUNT(*) AS total_sessions,

                COALESCE(SUM(plastic), 0)
                    AS total_plastic,

                COALESCE(SUM(glass), 0)
                    AS total_glass,

                COALESCE(SUM(metal), 0)
                    AS total_metal,

                COALESCE(SUM(recovered_deposit), 0)
                    AS total_deposit,

                COALESCE(SUM(xp_earned), 0)
                    AS recycling_xp

            FROM recycling_sessions

            WHERE user_id = ?
        """, (user_id,)).fetchone()

        friends_count = conn.execute("""
            SELECT COUNT(*)

            FROM friendships

            WHERE status = 'accepted'

                AND (
                    requester_id = ?
                    OR receiver_id = ?
                )
        """, (
            user_id,
            user_id
        )).fetchone()[0]

        challenges = conn.execute("""
            SELECT

                COUNT(*) AS completed_challenges,

                COALESCE(SUM(cp.is_winner), 0)
                    AS challenges_won,

                COALESCE(
                    SUM(
                        CASE

                            WHEN cp.reward_granted = 1

                            THEN c.reward_xp

                            ELSE 0

                        END
                    ),
                    0
                ) AS challenge_bonus_xp

            FROM challenge_participants cp

            JOIN challenges c
                ON c.id = cp.challenge_id

            WHERE cp.user_id = ?

                AND cp.invitation_status = 'accepted'

                AND c.status = 'completed'

        """, (user_id,)).fetchone()

        profile = dict(user)

        profile.update(dict(recycling))

        profile.update(dict(challenges))

        profile["friends_count"] = friends_count

        material_total = (
            profile["total_plastic"]
            + profile["total_glass"]
            + profile["total_metal"]
        )

        profile["materials"] = []

        materials = [
            ("Plastic", "plastic", "bottle-water"),
            ("Glass", "glass", "wine-bottle"),
            ("Metal", "metal", "recycle")
        ]

        for name, key, icon in materials:

            amount = profile[f"total_{key}"]

            percent = (
                round(amount / material_total * 100, 1)
                if material_total > 0
                else 0
            )

            profile["materials"].append({
                "name": name,
                "key": key,
                "icon": icon,
                "amount": amount,
                "percent": percent
            })

        return profile

    finally:

        conn.close()


# UPDATE ACCOUNT INFORMATION

def update_account(
    user_id,
    username,
    email,
    current_password
):

    username = username.strip()

    email = email.strip().lower()

    if not 3 <= len(username) <= 30:

        return False, "Username must contain 3-30 characters."

    if not re.fullmatch(r"[\w.-]+", username):

        return False, (
            "Username can contain letters, numbers, "
            "underscores, dots and hyphens."
        )

    if (
        len(email) > 254
        or not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email
        )
    ):

        return False, "Please enter a valid email address."

    conn = get_db_connection()

    try:

        user = conn.execute("""
            SELECT password_hash
            FROM users
            WHERE id = ?
        """, (user_id,)).fetchone()

        if user is None:

            return False, "Account not found."

        if not check_password_hash(
            user["password_hash"],
            current_password
        ):

            return False, "Current password is incorrect."

        cursor = conn.execute("""
            UPDATE users

            SET username = ?,
                email = ?

            WHERE id = ?
                AND password_hash = ?
        """, (
            username,
            email,
            user_id,
            user["password_hash"]
        ))

        if cursor.rowcount != 1:

            conn.rollback()

            return False, "Account changed. Please try again."

        conn.commit()

        return True, "Account information updated successfully!"

    except sqlite3.IntegrityError as error:

        conn.rollback()

        if "UNIQUE constraint failed" in str(error):

            return False, "Username or email already exists."

        return False, "Could not update account information."

    finally:

        conn.close()


# CHANGE ACCOUNT PASSWORD

def change_password(
    user_id,
    current_password,
    new_password,
    confirm_password
):

    if new_password != confirm_password:

        return False, "New passwords do not match."

    if not 8 <= len(new_password) <= 128:

        return False, (
            "Password must contain 8-128 characters."
        )

    if new_password == current_password:

        return False, (
            "New password must be different from the current password."
        )

    conn = get_db_connection()

    try:

        user = conn.execute("""
            SELECT password_hash

            FROM users

            WHERE id = ?
        """, (user_id,)).fetchone()

        if user is None:

            return False, "Account not found."

        if not check_password_hash(
            user["password_hash"],
            current_password
        ):

            return False, "Current password is incorrect."

        new_password_hash = generate_password_hash(
            new_password
        )

        cursor = conn.execute("""
            UPDATE users

            SET password_hash = ?

            WHERE id = ?
                AND password_hash = ?
        """, (
            new_password_hash,
            user_id,
            user["password_hash"]
        ))

        if cursor.rowcount != 1:

            conn.rollback()

            return False, "Account changed. Please try again."

        conn.commit()

        return True, "Password changed successfully!"

    finally:

        conn.close()
