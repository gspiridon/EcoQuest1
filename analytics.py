
from datetime import datetime, timedelta, timezone
from database import get_db_connection


def get_user_analytics(user_id):

    conn = get_db_connection()

    today = datetime.now(timezone.utc).date()

    start_date = today - timedelta(days=6)

    try:

        # RECYCLING ACTIVITY - LAST 7 DAYS

        daily_rows = conn.execute("""
            SELECT
                DATE(created_at) AS day,
                SUM(total_packages) AS total
            FROM recycling_sessions
            WHERE user_id = ?
              AND DATE(created_at) BETWEEN ? AND ?
            GROUP BY DATE(created_at)
            ORDER BY day
        """, (
            user_id,
            start_date.isoformat(),
            today.isoformat()
        )).fetchall()


        # MATERIAL DISTRIBUTION

        materials = conn.execute("""
            SELECT
                COALESCE(SUM(plastic), 0) AS plastic,
                COALESCE(SUM(glass), 0) AS glass,
                COALESCE(SUM(metal), 0) AS metal,
                COUNT(*) AS session_count,
                COALESCE(SUM(total_packages), 0) AS total
            FROM recycling_sessions
            WHERE user_id = ?
        """, (user_id,)).fetchone()

    finally:

        conn.close()


    # INCLUDE DAYS WITHOUT ACTIVITY

    daily_lookup = {
        row["day"]: row["total"]
        for row in daily_rows
    }

    weekly_activity = []

    for index in range(7):

        day = start_date + timedelta(days=index)

        total = daily_lookup.get(
            day.isoformat(), 0
        )

        weekly_activity.append({
            "day": day.strftime("%a"),
            "date": day.strftime("%d %b"),
            "total": total
        })


    # CALCULATE BAR HEIGHTS

    max_daily_total = max(
        1,
        max(day["total"] for day in weekly_activity)
    )

    for day in weekly_activity:

        day["height"] = round(
            day["total"] / max_daily_total * 100, 2
        )


    # CALCULATE MATERIAL PERCENTAGES

    total_packages = materials["total"]

    plastic = materials["plastic"]

    glass = materials["glass"]

    metal = materials["metal"]

    if total_packages > 0:

        plastic_percent = round(
            plastic / total_packages * 100, 1
        )

        glass_percent = round(
            glass / total_packages * 100, 1
        )

        metal_percent = round(
            metal / total_packages * 100, 1
        )

    else:

        plastic_percent = 0
        glass_percent = 0
        metal_percent = 0


    session_count = materials["session_count"]

    average_packages = round(
        total_packages / session_count, 1
    ) if session_count else 0


    return {
        "weekly_activity": weekly_activity,

        "weekly_total": sum(
            day["total"] for day in weekly_activity
        ),

        "plastic": plastic,
        "glass": glass,
        "metal": metal,

        "plastic_percent": plastic_percent,
        "glass_percent": glass_percent,
        "metal_percent": metal_percent,

        "total_packages": total_packages,
        "session_count": session_count,
        "average_packages": average_packages
    }
