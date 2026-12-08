
from database import get_db_connection


# CHALLENGE TYPES

CHALLENGE_TYPES = {
    "race": {
        "name": "Race to Target",
        "reward": 250,
        "icon": "flag-checkered"
    },
    "marathon": {
        "name": "Recycling Marathon",
        "reward": 300,
        "icon": "trophy"
    },
    "team": {
        "name": "Team Goal",
        "reward": 200,
        "icon": "people-group"
    }
}


# DATABASE INITIALIZATION

def init_challenges_tables():

    conn = get_db_connection()

    try:

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS challenges (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                creator_id INTEGER NOT NULL,

                title TEXT NOT NULL,

                challenge_type TEXT NOT NULL
                    CHECK(challenge_type IN (
                        'race', 'marathon', 'team'
                    )),

                target INTEGER NOT NULL DEFAULT 0,

                duration_days INTEGER NOT NULL
                    CHECK(duration_days BETWEEN 1 AND 30),

                reward_xp INTEGER NOT NULL,

                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK(status IN (
                        'pending', 'active',
                        'completed', 'cancelled'
                    )),

                created_at TIMESTAMP
                    DEFAULT CURRENT_TIMESTAMP,

                starts_at TIMESTAMP,

                ends_at TIMESTAMP,

                completed_at TIMESTAMP,

                FOREIGN KEY(creator_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS
                challenge_participants (

                challenge_id INTEGER NOT NULL,

                user_id INTEGER NOT NULL,

                invitation_status TEXT NOT NULL
                    DEFAULT 'pending'
                    CHECK(invitation_status IN (
                        'pending', 'accepted', 'declined'
                    )),

                progress INTEGER NOT NULL DEFAULT 0,

                is_winner INTEGER NOT NULL DEFAULT 0,

                reward_granted INTEGER NOT NULL DEFAULT 0,

                PRIMARY KEY(challenge_id, user_id),

                FOREIGN KEY(challenge_id)
                    REFERENCES challenges(id)
                    ON DELETE CASCADE,

                FOREIGN KEY(user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS
                idx_challenge_participant_user

            ON challenge_participants(user_id);

            CREATE INDEX IF NOT EXISTS
                idx_challenge_status

            ON challenges(status, ends_at);
        """)

        conn.commit()

    finally:

        conn.close()


# CREATE CHALLENGE

def create_challenge(
    creator_id,
    title,
    challenge_type,
    target,
    duration_days,
    friend_ids
):

    title = title.strip()

    if not 3 <= len(title) <= 60:
        return False, "Title must contain 3-60 characters."

    if challenge_type not in CHALLENGE_TYPES:
        return False, "Invalid challenge type."

    if not 1 <= duration_days <= 30:
        return False, "Duration must be between 1 and 30 days."

    if challenge_type == "marathon":

        target = 0

    elif not 1 <= target <= 10000:

        return False, "Target must be between 1 and 10000."

    friend_ids = set(friend_ids)

    if creator_id in friend_ids:
        return False, "You cannot invite yourself."

    if not 1 <= len(friend_ids) <= 5:
        return False, "Invite between 1 and 5 friends."

    conn = get_db_connection()

    try:

        conn.execute("BEGIN IMMEDIATE")

        # Validate that every invited user is a friend

        for friend_id in friend_ids:

            friendship = conn.execute("""
                SELECT id
                FROM friendships

                WHERE status = 'accepted'

                AND (
                    (
                        requester_id = ?
                        AND receiver_id = ?
                    )

                    OR

                    (
                        requester_id = ?
                        AND receiver_id = ?
                    )
                )
            """, (
                creator_id,
                friend_id,
                friend_id,
                creator_id
            )).fetchone()

            if not friendship:

                conn.rollback()

                return False, "You can only invite your friends."

        reward = CHALLENGE_TYPES[challenge_type]["reward"]

        cursor = conn.execute("""
            INSERT INTO challenges (
                creator_id,
                title,
                challenge_type,
                target,
                duration_days,
                reward_xp
            )

            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            creator_id,
            title,
            challenge_type,
            target,
            duration_days,
            reward
        ))

        challenge_id = cursor.lastrowid

        # The creator automatically accepts

        conn.execute("""
            INSERT INTO challenge_participants (
                challenge_id,
                user_id,
                invitation_status
            )

            VALUES (?, ?, 'accepted')
        """, (
            challenge_id,
            creator_id
        ))

        # Add invited friends

        for friend_id in friend_ids:

            conn.execute("""
                INSERT INTO challenge_participants (
                    challenge_id,
                    user_id,
                    invitation_status
                )

                VALUES (?, ?, 'pending')
            """, (
                challenge_id,
                friend_id
            ))

        conn.commit()

        return True, "Challenge created! Invitations sent."

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()


# ACCEPT OR DECLINE INVITATION

def respond_to_challenge(
    user_id,
    challenge_id,
    accept
):

    conn = get_db_connection()

    try:

        conn.execute("BEGIN IMMEDIATE")

        invitation = conn.execute("""
            SELECT cp.user_id

            FROM challenge_participants cp

            JOIN challenges c
                ON c.id = cp.challenge_id

            WHERE cp.challenge_id = ?

                AND cp.user_id = ?

                AND cp.invitation_status = 'pending'

                AND c.status = 'pending'
        """, (
            challenge_id,
            user_id
        )).fetchone()

        if not invitation:

            conn.rollback()

            return False, "Invitation not found."

        if not accept:

            conn.execute("""
                UPDATE challenge_participants

                SET invitation_status = 'declined'

                WHERE challenge_id = ?
                    AND user_id = ?
            """, (
                challenge_id,
                user_id
            ))

            conn.execute("""
                UPDATE challenges

                SET status = 'cancelled',
                    completed_at = CURRENT_TIMESTAMP

                WHERE id = ?
            """, (challenge_id,))

            conn.commit()

            return True, "Invitation declined."

        conn.execute("""
            UPDATE challenge_participants

            SET invitation_status = 'accepted'

            WHERE challenge_id = ?
                AND user_id = ?
        """, (
            challenge_id,
            user_id
        ))

        remaining = conn.execute("""
            SELECT COUNT(*)

            FROM challenge_participants

            WHERE challenge_id = ?

                AND invitation_status != 'accepted'
        """, (challenge_id,)).fetchone()[0]

        # Start when everyone has accepted

        if remaining == 0:

            conn.execute("""
                UPDATE challenges

                SET
                    status = 'active',

                    starts_at = CURRENT_TIMESTAMP,

                    ends_at = DATETIME(
                        'now',
                        '+' || duration_days || ' days'
                    )

                WHERE id = ?
            """, (challenge_id,))

            message = "Everyone accepted. Challenge started!"

        else:

            message = "Invitation accepted. Waiting for friends."

        conn.commit()

        return True, message

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()


# CANCEL A PENDING CHALLENGE

def cancel_challenge(user_id, challenge_id):

    conn = get_db_connection()

    try:

        cursor = conn.execute("""
            UPDATE challenges

            SET status = 'cancelled',

                completed_at = CURRENT_TIMESTAMP

            WHERE id = ?

                AND creator_id = ?

                AND status = 'pending'
        """, (
            challenge_id,
            user_id
        ))

        conn.commit()

        if cursor.rowcount == 1:

            return True, "Challenge cancelled."

        return False, "Challenge cannot be cancelled."

    finally:

        conn.close()


# COMPLETE CHALLENGE AND AWARD XP

def complete_challenge(
    conn,
    challenge_id,
    winner_ids
):

    challenge = conn.execute("""
        SELECT reward_xp

        FROM challenges

        WHERE id = ?
            AND status = 'active'
    """, (challenge_id,)).fetchone()

    if not challenge:
        return

    conn.execute("""
        UPDATE challenges

        SET status = 'completed',

            completed_at = CURRENT_TIMESTAMP

        WHERE id = ?
    """, (challenge_id,))

    reward_xp = challenge["reward_xp"]

    for winner_id in set(winner_ids):

        cursor = conn.execute("""
            UPDATE challenge_participants

            SET
                is_winner = 1,

                reward_granted = 1

            WHERE challenge_id = ?

                AND user_id = ?

                AND invitation_status = 'accepted'

                AND reward_granted = 0
        """, (
            challenge_id,
            winner_id
        ))

        if cursor.rowcount == 1:

            conn.execute("""
                UPDATE users

                SET xp = xp + ?

                WHERE id = ?
            """, (
                reward_xp,
                winner_id
            ))


# FINALIZE EXPIRED CHALLENGES

def finalize_expired_challenges(conn):

    expired = conn.execute("""
        SELECT id, challenge_type

        FROM challenges

        WHERE status = 'active'

            AND ends_at <= CURRENT_TIMESTAMP
    """).fetchall()

    for challenge in expired:

        challenge_id = challenge["id"]

        winner_ids = []

        # Marathon winners are determined at the deadline

        if challenge["challenge_type"] == "marathon":

            participants = conn.execute("""
                SELECT user_id, progress

                FROM challenge_participants

                WHERE challenge_id = ?

                    AND invitation_status = 'accepted'

                ORDER BY progress DESC
            """, (challenge_id,)).fetchall()

            if participants:

                best_progress = participants[0]["progress"]

                if best_progress > 0:

                    winner_ids = [
                        person["user_id"]

                        for person in participants

                        if person["progress"] == best_progress
                    ]

        # Race and team challenges that expire
        # without reaching their target have no winners

        complete_challenge(
            conn,
            challenge_id,
            winner_ids
        )


# REFRESH EXPIRED CHALLENGES

def refresh_challenges():

    conn = get_db_connection()

    try:

        conn.execute("BEGIN IMMEDIATE")

        finalize_expired_challenges(conn)

        conn.commit()

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()


# UPDATE PROGRESS AFTER RECYCLING

def update_challenge_progress(
    conn,
    user_id,
    session_id
):

    recycling_session = conn.execute("""
        SELECT total_packages, created_at

        FROM recycling_sessions

        WHERE id = ?

            AND user_id = ?
    """, (
        session_id,
        user_id
    )).fetchone()

    if recycling_session is None:

        raise ValueError("Recycling session not found.")

    packages = recycling_session["total_packages"]

    recorded_at = recycling_session["created_at"]

    active_challenges = conn.execute("""
        SELECT c.*

        FROM challenges c

        JOIN challenge_participants cp
            ON cp.challenge_id = c.id

        WHERE cp.user_id = ?

            AND cp.invitation_status = 'accepted'

            AND c.status = 'active'

            AND c.starts_at <= ?

            AND c.ends_at > ?
    """, (
        user_id,
        recorded_at,
        recorded_at
    )).fetchall()

    for challenge in active_challenges:

        challenge_id = challenge["id"]

        conn.execute("""
            UPDATE challenge_participants

            SET progress = progress + ?

            WHERE challenge_id = ?

                AND user_id = ?
        """, (
            packages,
            challenge_id,
            user_id
        ))

        participants = conn.execute("""
            SELECT user_id, progress

            FROM challenge_participants

            WHERE challenge_id = ?

                AND invitation_status = 'accepted'
        """, (challenge_id,)).fetchall()

        # RACE TO TARGET

        if challenge["challenge_type"] == "race":

            current_progress = next(
                person["progress"]

                for person in participants

                if person["user_id"] == user_id
            )

            if current_progress >= challenge["target"]:

                complete_challenge(
                    conn,
                    challenge_id,
                    [user_id]
                )

        # TEAM GOAL

        elif challenge["challenge_type"] == "team":

            team_progress = sum(
                person["progress"]
                for person in participants
            )

            if team_progress >= challenge["target"]:

                winner_ids = [
                    person["user_id"]
                    for person in participants
                ]

                complete_challenge(
                    conn,
                    challenge_id,
                    winner_ids
                )

        # Marathon results are calculated at deadline

    finalize_expired_challenges(conn)


# GET USER CHALLENGES

def get_user_challenges(user_id):

    conn = get_db_connection()

    try:

        rows = conn.execute("""
            SELECT

                c.*,

                u.username AS creator_name,

                cp.invitation_status AS my_invitation,

                cp.progress AS my_progress,

                cp.is_winner AS my_winner,

                cp.reward_granted AS my_reward

            FROM challenges c

            JOIN challenge_participants cp
                ON cp.challenge_id = c.id

            JOIN users u
                ON u.id = c.creator_id

            WHERE cp.user_id = ?

            ORDER BY

                CASE c.status
                    WHEN 'active' THEN 1
                    WHEN 'pending' THEN 2
                    WHEN 'completed' THEN 3
                    ELSE 4
                END,

                c.id DESC
        """, (user_id,)).fetchall()

        results = []

        for row in rows:

            challenge = dict(row)

            participants = conn.execute("""
                SELECT

                    cp.*,

                    u.username

                FROM challenge_participants cp

                JOIN users u
                    ON u.id = cp.user_id

                WHERE cp.challenge_id = ?

                ORDER BY cp.progress DESC, u.username
            """, (challenge["id"],)).fetchall()

            challenge["participants"] = [
                dict(person)
                for person in participants
            ]

            details = CHALLENGE_TYPES[
                challenge["challenge_type"]
            ]

            challenge["type_name"] = details["name"]

            challenge["icon"] = details["icon"]

            challenge["team_progress"] = sum(
                person["progress"]

                for person in challenge["participants"]
            )

            # Calculate progress bars

            target = challenge["target"]

            highest = max(
                (
                    person["progress"]

                    for person in challenge["participants"]
                ),
                default=0
            )

            for person in challenge["participants"]:

                denominator = (
                    target if target > 0
                    else max(1, highest)
                )

                person["percent"] = min(
                    100,
                    int(
                        person["progress"]
                        / denominator * 100
                    )
                )

            challenge["team_percent"] = (
                min(
                    100,
                    int(
                        challenge["team_progress"]
                        / target * 100
                    )
                )

                if target > 0 else 0
            )

            challenge["winners"] = [
                person["username"]

                for person in challenge["participants"]

                if person["is_winner"]
            ]

            results.append(challenge)

        return results

    finally:

        conn.close()


if __name__ == "__main__":

    init_challenges_tables()

    print("Challenge tables initialized successfully.")
