
from database import get_db_connection


# INITIALIZE FRIENDSHIPS TABLE

def init_friendships_table():

    conn = get_db_connection()

    try:

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS friendships (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                requester_id INTEGER NOT NULL,

                receiver_id INTEGER NOT NULL,

                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK(status IN ('pending', 'accepted')),

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                accepted_at TIMESTAMP,

                CHECK(requester_id != receiver_id),

                FOREIGN KEY(requester_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE,

                FOREIGN KEY(receiver_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            );

            CREATE UNIQUE INDEX IF NOT EXISTS
                unique_friendship_pair

            ON friendships (
                MIN(requester_id, receiver_id),
                MAX(requester_id, receiver_id)
            );

            CREATE INDEX IF NOT EXISTS
                idx_friendship_receiver

            ON friendships(receiver_id, status);

            CREATE INDEX IF NOT EXISTS
                idx_friendship_requester

            ON friendships(requester_id, status);
        """)

        conn.commit()

    finally:

        conn.close()


# SEARCH USERS

def search_users(user_id, search_term):

    search_term = search_term.strip()[:30]

    if not search_term:
        return []

    conn = get_db_connection()

    try:

        rows = conn.execute("""
            SELECT
                u.id,
                u.username,
                u.xp,
                u.total_recycled,

                f.id AS friendship_id,

                CASE
                    WHEN f.status = 'accepted'
                        THEN 'friends'

                    WHEN f.status = 'pending'
                         AND f.requester_id = ?
                        THEN 'outgoing'

                    WHEN f.status = 'pending'
                        THEN 'incoming'

                    ELSE 'none'
                END AS relationship_status

            FROM users u

            LEFT JOIN friendships f
                ON (
                    f.requester_id = ?
                    AND f.receiver_id = u.id
                )
                OR (
                    f.receiver_id = ?
                    AND f.requester_id = u.id
                )

            WHERE u.id != ?

                AND INSTR(
                    LOWER(u.username),
                    LOWER(?)
                ) > 0

            ORDER BY u.username COLLATE NOCASE

            LIMIT 30
        """, (
            user_id,
            user_id,
            user_id,
            user_id,
            search_term
        )).fetchall()

        return [dict(row) for row in rows]

    finally:

        conn.close()


# GET FRIENDS

def get_friends(user_id):

    conn = get_db_connection()

    try:

        rows = conn.execute("""
            SELECT
                f.id AS friendship_id,

                u.id,
                u.username,
                u.xp,
                u.total_recycled,

                f.accepted_at

            FROM friendships f

            JOIN users u
                ON u.id = CASE

                    WHEN f.requester_id = ?
                        THEN f.receiver_id

                    ELSE f.requester_id

                END

            WHERE f.status = 'accepted'

                AND (
                    f.requester_id = ?
                    OR f.receiver_id = ?
                )

            ORDER BY u.xp DESC, u.username
        """, (
            user_id,
            user_id,
            user_id
        )).fetchall()

        return [dict(row) for row in rows]

    finally:

        conn.close()


# GET INCOMING REQUESTS

def get_incoming_requests(user_id):

    conn = get_db_connection()

    try:

        rows = conn.execute("""
            SELECT
                f.id AS friendship_id,
                f.created_at,

                u.id,
                u.username,
                u.xp,
                u.total_recycled

            FROM friendships f

            JOIN users u
                ON u.id = f.requester_id

            WHERE f.receiver_id = ?

                AND f.status = 'pending'

            ORDER BY f.created_at DESC
        """, (user_id,)).fetchall()

        return [dict(row) for row in rows]

    finally:

        conn.close()


# GET OUTGOING REQUESTS

def get_outgoing_requests(user_id):

    conn = get_db_connection()

    try:

        rows = conn.execute("""
            SELECT
                f.id AS friendship_id,
                f.created_at,

                u.id,
                u.username,
                u.xp,
                u.total_recycled

            FROM friendships f

            JOIN users u
                ON u.id = f.receiver_id

            WHERE f.requester_id = ?

                AND f.status = 'pending'

            ORDER BY f.created_at DESC
        """, (user_id,)).fetchall()

        return [dict(row) for row in rows]

    finally:

        conn.close()


# SEND FRIEND REQUEST

def send_friend_request(user_id, receiver_id):

    if user_id == receiver_id:

        return False, "You cannot add yourself."

    conn = get_db_connection()

    try:

        # Prevent concurrent duplicate requests

        conn.execute("BEGIN IMMEDIATE")

        receiver = conn.execute("""
            SELECT id, username
            FROM users
            WHERE id = ?
        """, (receiver_id,)).fetchone()

        if receiver is None:

            conn.rollback()

            return False, "User not found."

        existing = conn.execute("""
            SELECT id, status
            FROM friendships

            WHERE (
                requester_id = ?
                AND receiver_id = ?
            )

            OR (
                requester_id = ?
                AND receiver_id = ?
            )
        """, (
            user_id,
            receiver_id,
            receiver_id,
            user_id
        )).fetchone()

        if existing:

            conn.rollback()

            if existing["status"] == "accepted":

                return False, "You are already friends."

            return False, "A friend request already exists."

        conn.execute("""
            INSERT INTO friendships (
                requester_id,
                receiver_id,
                status
            )
            VALUES (?, ?, 'pending')
        """, (
            user_id,
            receiver_id
        ))

        conn.commit()

        return (
            True,
            f"Friend request sent to {receiver['username']}!"
        )

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()


# ACCEPT FRIEND REQUEST

def accept_friend_request(user_id, friendship_id):

    conn = get_db_connection()

    try:

        cursor = conn.execute("""
            UPDATE friendships

            SET
                status = 'accepted',
                accepted_at = CURRENT_TIMESTAMP

            WHERE id = ?

                AND receiver_id = ?

                AND status = 'pending'
        """, (
            friendship_id,
            user_id
        ))

        conn.commit()

        if cursor.rowcount == 1:

            return True, "Friend request accepted!"

        return False, "Friend request not found."

    finally:

        conn.close()


# DECLINE FRIEND REQUEST

def decline_friend_request(user_id, friendship_id):

    conn = get_db_connection()

    try:

        cursor = conn.execute("""
            DELETE FROM friendships

            WHERE id = ?

                AND receiver_id = ?

                AND status = 'pending'
        """, (
            friendship_id,
            user_id
        ))

        conn.commit()

        if cursor.rowcount == 1:

            return True, "Friend request declined."

        return False, "Friend request not found."

    finally:

        conn.close()


# CANCEL OUTGOING REQUEST

def cancel_friend_request(user_id, friendship_id):

    conn = get_db_connection()

    try:

        cursor = conn.execute("""
            DELETE FROM friendships

            WHERE id = ?

                AND requester_id = ?

                AND status = 'pending'
        """, (
            friendship_id,
            user_id
        ))

        conn.commit()

        if cursor.rowcount == 1:

            return True, "Friend request cancelled."

        return False, "Friend request not found."

    finally:

        conn.close()


# REMOVE FRIEND

def remove_friend(user_id, friendship_id):

    conn = get_db_connection()

    try:

        cursor = conn.execute("""
            DELETE FROM friendships

            WHERE id = ?

                AND status = 'accepted'

                AND (
                    requester_id = ?
                    OR receiver_id = ?
                )
        """, (
            friendship_id,
            user_id,
            user_id
        ))

        conn.commit()

        if cursor.rowcount == 1:

            return True, "Friend removed successfully."

        return False, "Friendship not found."

    finally:

        conn.close()


# RUN TABLE INITIALIZATION

if __name__ == "__main__":

    init_friendships_table()

    print("Friendships table initialized successfully.")
