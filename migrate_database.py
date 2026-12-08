
import sqlite3

from pathlib import Path
from datetime import datetime


DATABASE = Path(__file__).parent / "ecoquest.db"

BACKUP = Path(__file__).parent / (
    "ecoquest_backup_"
    + datetime.now().strftime("%Y%m%d_%H%M%S")
    + ".db"
)


def migrate_database():

    if not DATABASE.exists():

        print("Database not found.")

        return

    conn = sqlite3.connect(DATABASE)

    conn.row_factory = sqlite3.Row

    try:

        columns = conn.execute(
            "PRAGMA table_info(users)"
        ).fetchall()

        column_names = [
            column["name"]
            for column in columns
        ]

        if "faculty_id" not in column_names:

            print("Migration is not necessary.")

            return

        print("Old faculty_id column detected.")


        # CREATE DATABASE BACKUP

        backup_conn = sqlite3.connect(BACKUP)

        try:

            conn.backup(backup_conn)

        finally:

            backup_conn.close()

        print(f"Backup created: {BACKUP.name}")


        # COUNT EXISTING USERS

        users_before = conn.execute("""
            SELECT COUNT(*) FROM users
        """).fetchone()[0]


        # DISABLE FOREIGN KEYS DURING MIGRATION

        conn.execute("PRAGMA foreign_keys = OFF")

        conn.execute("BEGIN IMMEDIATE")


        # CREATE UPDATED USERS TABLE

        conn.execute("""
            CREATE TABLE users_new (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                username TEXT NOT NULL
                    COLLATE NOCASE UNIQUE,

                email TEXT NOT NULL
                    COLLATE NOCASE UNIQUE,

                password_hash TEXT NOT NULL,

                xp INTEGER NOT NULL DEFAULT 0,

                total_recycled INTEGER NOT NULL DEFAULT 0,

                created_at TIMESTAMP
                    DEFAULT CURRENT_TIMESTAMP
            )
        """)


        # COPY EXISTING USERS

        conn.execute("""
            INSERT INTO users_new (
                id,
                username,
                email,
                password_hash,
                xp,
                total_recycled,
                created_at
            )

            SELECT
                id,
                username,
                email,
                password_hash,
                xp,
                total_recycled,
                created_at

            FROM users
        """)


        # REPLACE OLD USERS TABLE

        conn.execute("DROP TABLE users")

        conn.execute("""
            ALTER TABLE users_new
            RENAME TO users
        """)


        # CHECK USER COUNT

        users_after = conn.execute("""
            SELECT COUNT(*) FROM users
        """).fetchone()[0]

        if users_before != users_after:

            raise RuntimeError(
                "User count mismatch."
            )


        # CHECK FOREIGN KEY INTEGRITY

        violations = conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if violations:

            raise RuntimeError(
                f"Foreign key violations: {violations}"
            )


        # SAVE MIGRATION

        conn.commit()

        print()
        print("=" * 45)
        print("DATABASE MIGRATION COMPLETED")
        print("=" * 45)
        print("faculty_id removed successfully.")
        print(f"Users before migration: {users_before}")
        print(f"Users after migration: {users_after}")
        print("Foreign key integrity: OK")
        print("=" * 45)

    except Exception as error:

        conn.rollback()

        print()
        print(f"Migration failed: {error}")
        print("Database changes rolled back.")

    finally:

        conn.execute("PRAGMA foreign_keys = ON")

        conn.close()


if __name__ == "__main__":

    migrate_database()
