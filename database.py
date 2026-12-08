
import sqlite3
from pathlib import Path

DATABASE = Path(__file__).parent / "ecoquest.db"


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db_connection()

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL COLLATE NOCASE UNIQUE,
            email TEXT NOT NULL COLLATE NOCASE UNIQUE,
            password_hash TEXT NOT NULL,
            xp INTEGER NOT NULL DEFAULT 0,
            total_recycled INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS recycling_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            plastic INTEGER NOT NULL DEFAULT 0
                CHECK(plastic >= 0),

            glass INTEGER NOT NULL DEFAULT 0
                CHECK(glass >= 0),

            metal INTEGER NOT NULL DEFAULT 0
                CHECK(metal >= 0),

            total_packages INTEGER NOT NULL
                CHECK(total_packages > 0),

            recovered_deposit REAL NOT NULL
                CHECK(recovered_deposit >= 0),

            xp_earned INTEGER NOT NULL
                CHECK(xp_earned >= 0),

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (user_id)
                REFERENCES users(id)
                ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_recycling_user
        ON recycling_sessions(user_id, created_at);
    """)

    conn.commit()
    conn.close()

    print("Database initialized successfully.")


if __name__ == "__main__":
    init_db()
