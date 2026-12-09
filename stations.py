from database import get_db_connection
from models import create_recycling_point

def init_stations_table():

    conn = get_db_connection()

    try:

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS recycling_points (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                osm_id TEXT NOT NULL UNIQUE,

                name TEXT NOT NULL,

                address TEXT NOT NULL,

                sector INTEGER
                    CHECK(sector BETWEEN 1 AND 6),

                latitude REAL NOT NULL
                    CHECK(latitude BETWEEN -90 AND 90),

                longitude REAL NOT NULL
                    CHECK(longitude BETWEEN -180 AND 180),

                operator TEXT,

                opening_hours TEXT,

                source TEXT NOT NULL
                    DEFAULT 'OpenStreetMap',

                updated_at TIMESTAMP
                    DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_station_sector
            ON recycling_points(sector);
        """)

        conn.commit()

    finally:

        conn.close()



def get_recycling_points():

    conn = get_db_connection()

    try:

        rows = conn.execute("""
            SELECT

                id,
                osm_id,
                name,
                address,
                sector,
                latitude,
                longitude,
                operator,
                opening_hours,
                return_type,
                source,
                updated_at

            FROM recycling_points

            ORDER BY name, address
        """).fetchall()


        points = []

        for row in rows:

            point = create_recycling_point(
                dict(row)
            )

            points.append(
                point.to_dict()
            )

        return points

    finally:

        conn.close()

def migrate_return_type():

    conn = get_db_connection()

    try:

        columns = conn.execute(
            "PRAGMA table_info(recycling_points)"
        ).fetchall()

        column_names = [
            column["name"]
            for column in columns
        ]

        if "return_type" not in column_names:

            conn.execute("""
                ALTER TABLE recycling_points

                ADD COLUMN return_type TEXT
                    NOT NULL DEFAULT 'UNKNOWN'
            """)

            conn.commit()

            print("Return type column added successfully.")

    finally:

        conn.close()



if __name__ == "__main__":

    init_stations_table()

    print("Recycling points table created.")
