
from database import get_db_connection
from datetime import datetime, timedelta, timezone


# LEADERBOARD OPTIONS

LEADERBOARD_METRICS = {
    "xp": {
        "label": "Experience Points",
        "unit": "XP",
        "icon": "bolt"
    },
    "recycled": {
        "label": "Packages Recycled",
        "unit": "packages",
        "icon": "recycle"
    },
    "wins": {
        "label": "Challenges Won",
        "unit": "wins",
        "icon": "trophy"
    }
}


# GET FRIENDS LEADERBOARD

def get_leaderboard(
    user_id,
    metric="xp",
    period="all"
):

    if metric not in LEADERBOARD_METRICS:
        metric = "xp"

    if period not in ("all", "weekly"):
        period = "all"

    now = datetime.now(timezone.utc)

    cutoff = (
        now - timedelta(days=7)
    ).strftime("%Y-%m-%d %H:%M:%S")

    conn = get_db_connection()

    try:

        rows = conn.execute("""
            WITH community AS (

                SELECT id AS user_id
                FROM users
                WHERE id = :user_id

                UNION

                SELECT
                    CASE
                        WHEN requester_id = :user_id
                        THEN receiver_id
                        ELSE requester_id
                    END AS user_id

                FROM friendships

                WHERE status = 'accepted'

                AND (
                    requester_id = :user_id
                    OR receiver_id = :user_id
                )
            ),

            recycling_stats AS (

                SELECT
                    rs.user_id,

                    SUM(rs.total_packages)
                        AS weekly_recycled,

                    SUM(rs.xp_earned)
                        AS weekly_recycling_xp

                FROM recycling_sessions rs

                JOIN community cm
                    ON cm.user_id = rs.user_id

                WHERE rs.created_at >= :cutoff

                GROUP BY rs.user_id
            ),

            challenge_stats AS (

                SELECT
                    cp.user_id,

                    COUNT(*) AS total_wins,

                    SUM(
                        CASE

                            WHEN (
                                CASE
                                    WHEN c.challenge_type = 'marathon'
                                    THEN c.ends_at
                                    ELSE c.completed_at
                                END
                            ) >= :cutoff

                            THEN 1
                            ELSE 0

                        END
                    ) AS weekly_wins,

                    SUM(
                        CASE

                            WHEN (
                                CASE
                                    WHEN c.challenge_type = 'marathon'
                                    THEN c.ends_at
                                    ELSE c.completed_at
                                END
                            ) >= :cutoff

                            THEN c.reward_xp
                            ELSE 0

                        END
                    ) AS weekly_bonus_xp

                FROM challenge_participants cp

                JOIN challenges c
                    ON c.id = cp.challenge_id

                JOIN community cm
                    ON cm.user_id = cp.user_id

                WHERE c.status = 'completed'

                    AND cp.is_winner = 1

                    AND cp.reward_granted = 1

                GROUP BY cp.user_id
            )

            SELECT

                u.id,

                u.username,

                u.xp AS total_xp,

                u.total_recycled,

                COALESCE(
                    cs.total_wins, 0
                ) AS total_wins,

                COALESCE(
                    rs.weekly_recycled, 0
                ) AS weekly_recycled,

                COALESCE(
                    rs.weekly_recycling_xp, 0
                ) AS weekly_recycling_xp,

                COALESCE(
                    cs.weekly_wins, 0
                ) AS weekly_wins,

                COALESCE(
                    cs.weekly_bonus_xp, 0
                ) AS weekly_bonus_xp

            FROM users u

            JOIN community cm
                ON cm.user_id = u.id

            LEFT JOIN recycling_stats rs
                ON rs.user_id = u.id

            LEFT JOIN challenge_stats cs
                ON cs.user_id = u.id

        """, {
            "user_id": user_id,
            "cutoff": cutoff
        }).fetchall()

    finally:

        conn.close()


    # PREPARE LEADERBOARD DATA

    entries = []

    for row in rows:

        person = dict(row)

        if period == "weekly":

            person["xp"] = (
                person["weekly_recycling_xp"]
                + person["weekly_bonus_xp"]
            )

            person["recycled"] = (
                person["weekly_recycled"]
            )

            person["wins"] = (
                person["weekly_wins"]
            )

        else:

            person["xp"] = person["total_xp"]

            person["recycled"] = (
                person["total_recycled"]
            )

            person["wins"] = person["total_wins"]

        person["score"] = person[metric]

        person["is_current_user"] = (
            person["id"] == user_id
        )

        entries.append(person)


    # SORT LEADERBOARD

    entries.sort(
        key=lambda person: (
            -person["score"],
            person["username"].casefold(),
            person["id"]
        )
    )


    # ASSIGN POSITIONS

    for index, person in enumerate(entries):

        person["rank"] = index + 1


    current_user = next(
        (
            person for person in entries
            if person["is_current_user"]
        ),
        None
    )


    # COMMUNITY STATISTICS

    community_xp = sum(
        person["xp"] for person in entries
    )

    community_recycled = sum(
        person["recycled"] for person in entries
    )

    community_wins = sum(
        person["wins"] for person in entries
    )


    return {

        "entries": entries,

        "podium": entries[:3],

        "current_user": current_user,

        "participant_count": len(entries),

        "community_xp": community_xp,

        "community_recycled": community_recycled,

        "community_wins": community_wins,

        "metric": metric,

        "period": period,

        "metric_label": (
            LEADERBOARD_METRICS[metric]["label"]
        ),

        "metric_unit": (
            LEADERBOARD_METRICS[metric]["unit"]
        ),

        "metric_icon": (
            LEADERBOARD_METRICS[metric]["icon"]
        )
    }
