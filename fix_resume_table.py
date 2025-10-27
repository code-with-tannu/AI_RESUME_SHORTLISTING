import sqlite3

# ✅ Change this if your DB file name is different
DB_FILE = r"C:/Users/ASUS/OneDrive/Desktop/AI_RESUME_SHORTLISTING/AI_RESUME_SHORTLISTING/database.db"


try:
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()

    # Check if 'resume' table exists
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='resume'")
    if not cur.fetchone():
        print("❌ Table 'resume' not found in", DB_FILE)
    else:
        print("✅ 'resume' table found.")

        # Check existing columns
        cur.execute("PRAGMA table_info(resume)")
        columns = [col[1] for col in cur.fetchall()]
        print("📋 Existing columns:", columns)

        # Add hr_status if missing
        if "hr_status" not in columns:
            cur.execute("ALTER TABLE resume ADD COLUMN hr_status TEXT DEFAULT 'Pending'")
            print("🟢 Added column 'hr_status'")

        # Add hr_feedback if missing
        if "hr_feedback" not in columns:
            cur.execute("ALTER TABLE resume ADD COLUMN hr_feedback TEXT")
            print("🟢 Added column 'hr_feedback'")

        conn.commit()
        print("✅ Database updated successfully!")

except Exception as e:
    print("⚠️ Error:", e)
finally:
    conn.close()
