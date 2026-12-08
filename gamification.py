
from database import get_db_connection


# ACHIEVEMENT DEFINITIONS

ACHIEVEMENTS = [
    {
        "id": "first_step",
        "name": "First Step",
        "description": "Return your first SGR package.",
        "icon": "seedling",
        "color": "green",
        "metric": "total",
        "target": 1,
        "unit": "packages"
    },
    {
        "id": "eco_starter",
        "name": "Eco Starter",
        "description": "Return 25 packages.",
        "icon": "recycle",
        "color": "green",
        "metric": "total",
        "target": 25,
        "unit": "packages"
    },
    {
        "id": "century_club",
        "name": "Century Club",
        "description": "Return 100 packages.",
        "icon": "star",
        "color": "orange",
        "metric": "total",
        "target": 100,
        "unit": "packages"
    },
    {
        "id": "recycling_hero",
        "name": "Recycling Hero",
        "description": "Return 250 packages.",
        "icon": "trophy",
        "color": "orange",
        "metric": "total",
        "target": 250,
        "unit": "packages"
    },
    {
        "id": "planet_guardian",
        "name": "Planet Guardian",
        "description": "Return 500 packages.",
        "icon": "earth-europe",
        "color": "green",
        "metric": "total",
        "target": 500,
        "unit": "packages"
    },
    {
        "id": "eco_saver",
        "name": "Eco Saver",
        "description": "Recover 50 RON in SGR deposits.",
        "icon": "wallet",
        "color": "purple",
        "metric": "deposit",
        "target": 50,
        "unit": "RON"
    },
    {
        "id": "plastic_fighter",
        "name": "Plastic Fighter",
        "description": "Return 100 plastic packages.",
        "icon": "bottle-water",
        "color": "blue",
        "metric": "plastic",
        "target": 100,
        "unit": "packages"
    },
    {
        "id": "glass_guardian",
        "name": "Glass Guardian",
        "description": "Return 50 glass packages.",
        "icon": "wine-bottle",
        "color": "green",
        "metric": "glass",
        "target": 50,
        "unit": "packages"
    },
    {
        "id": "metal_master",
        "name": "Metal Master",
        "description": "Return 50 metal packages.",
        "icon": "medal",
        "color": "orange",
        "metric": "metal",
        "target": 50,
        "unit": "packages"
    }
]


# CALCULATE USER ACHIEVEMENTS

def get_user_achievements(user_id):

    conn = get_db_connection()

    try:

        stats = conn.execute("""
            SELECT
                COALESCE(SUM(total_packages), 0) AS total,
                COALESCE(SUM(plastic), 0) AS plastic,
                COALESCE(SUM(glass), 0) AS glass,
                COALESCE(SUM(metal), 0) AS metal,
                COALESCE(SUM(recovered_deposit), 0) AS deposit
            FROM recycling_sessions
            WHERE user_id = ?
        """, (user_id,)).fetchone()

    finally:

        conn.close()

    achievements = []

    for definition in ACHIEVEMENTS:

        achievement = definition.copy()

        current = stats[achievement["metric"]]

        target = achievement["target"]

        unlocked = current >= target

        progress = min(
            100,
            int(current / target * 100)
        )

        achievement["current"] = min(current, target)

        achievement["unlocked"] = unlocked

        achievement["progress"] = progress

        achievements.append(achievement)

    unlocked_count = sum(
        1 for achievement in achievements
        if achievement["unlocked"]
    )

    total_count = len(achievements)

    overall_progress = int(
        unlocked_count / total_count * 100
    )

    return {
        "items": achievements,
        "unlocked_count": unlocked_count,
        "total_count": total_count,
        "overall_progress": overall_progress
    }
