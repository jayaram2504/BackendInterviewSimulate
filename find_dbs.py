import os
import sqlite3

def find_dbs(start_dir):
    for root, dirs, files in os.walk(start_dir):
        if 'venv' in root or '.git' in root:
            continue
        for file in files:
            if file.endswith('.db'):
                db_path = os.path.join(root, file)
                print("Found DB:", db_path)
                try:
                    conn = sqlite3.connect(db_path)
                    c = conn.cursor()
                    c.execute("SELECT name FROM sqlite_master WHERE type='table';")
                    tables = c.fetchall()
                    print("  Tables:", tables)
                    for t in tables:
                        tname = t[0]
                        c.execute(f"SELECT COUNT(*) FROM {tname};")
                        count = c.fetchone()[0]
                        print(f"  Table '{tname}': {count} rows")
                    conn.close()
                except Exception as e:
                    print("  Error:", e)

find_dbs("C:\\Users\\jayat\\backend-interview-simulator")
