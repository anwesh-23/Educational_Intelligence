"""
init_db.py -- Database Initializer (fixed)
Runs schema.sql via the mysql CLI, then seeds Users with bcrypt passwords.
Usage: python init_db.py
"""
import os
import sys
import subprocess
import bcrypt
import mysql.connector
from dotenv import load_dotenv

load_dotenv()

DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '3306')
DB_USER = os.getenv('DB_USER', 'root')
DB_PASS = os.getenv('DB_PASSWORD', '')
DB_NAME = os.getenv('DB_NAME', 'educational_intelligence')

MYSQL_CLI = r"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
SCHEMA_FILE = os.path.join(os.path.dirname(__file__), 'schema.sql')


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def run_mysql_cli(sql_file, mysql_cli=MYSQL_CLI):
    """Execute a .sql file using the mysql CLI tool."""
    cmd2 = [mysql_cli, f'-u{DB_USER}', f'-h{DB_HOST}', f'-P{DB_PORT}']
    if DB_PASS:
        cmd2.append(f'-p{DB_PASS}')

    print(f"[*] Executing schema via mysql CLI ({mysql_cli})...")
    with open(sql_file, 'rb') as f:
        result = subprocess.run(cmd2, input=f.read(), capture_output=True)

    if result.stdout:
        print(result.stdout.decode('utf-8', errors='replace'))
    if result.stderr:
        stderr = result.stderr.decode('utf-8', errors='replace')
        for line in stderr.splitlines():
            if 'ERROR' in line:
                print(f"  [ERROR] {line}")
            elif line.strip() and 'Warning' not in line and 'warning' not in line:
                print(f"  [INFO]  {line}")
    return result.returncode


def main():
    # --- Step 1: Check mysql CLI exists ---
    mysql_cli = MYSQL_CLI
    if not os.path.exists(mysql_cli):
        mysql_cli = 'mysql'

    print("[*] Connecting to MySQL to verify access...")
    try:
        conn = mysql.connector.connect(
            host=DB_HOST, port=int(DB_PORT),
            user=DB_USER, password=DB_PASS
        )
        conn.close()
        print("[OK] MySQL is reachable.")
    except mysql.connector.Error as e:
        print(f"[ERROR] Cannot connect: {e}")
        print("  Make sure MySQL is running. Default: root with no password on localhost:3306")
        sys.exit(1)

    # --- Step 2: Run schema.sql via CLI ---
    rc = run_mysql_cli(SCHEMA_FILE, mysql_cli)
    if rc != 0:
        print(f"[WARN] mysql CLI returned code {rc}. Trying Python fallback...")
        _run_schema_python()
    else:
        print("[OK] Schema applied successfully via mysql CLI.")

    # --- Step 3: Seed Users with bcrypt passwords ---
    print("[*] Seeding Users table with bcrypt-hashed passwords...")
    try:
        conn = mysql.connector.connect(
            host=DB_HOST, port=int(DB_PORT),
            user=DB_USER, password=DB_PASS,
            database=DB_NAME
        )
        cursor = conn.cursor()

        default_pass = hash_password('password123')
        users = [
            ('alice@university.edu',   default_pass, 'student', 1),
            ('bob@university.edu',     default_pass, 'student', 2),
            ('charlie@university.edu', default_pass, 'student', 3),
            ('david@university.edu',   default_pass, 'student', 4),
            ('eva@university.edu',     default_pass, 'student', 5),
            ('frank@university.edu',   default_pass, 'student', 6),
            ('jane@university.edu',    default_pass, 'teacher', 1),
            ('kumar@university.edu',   default_pass, 'teacher', 2),
            ('patel@university.edu',   default_pass, 'teacher', 3),
            ('admin@university.edu',   default_pass, 'admin',   1),
        ]

        cursor.executemany("""
            INSERT INTO Users (Email, Password_Hash, Role, Reference_ID)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE Password_Hash = VALUES(Password_Hash)
        """, users)
        conn.commit()
        print(f"[OK] Inserted/updated {len(users)} user accounts.")

        # --- Step 4: Recalculate analytics ---
        print("[*] Recalculating analytics for all 6 students...")
        for sid in range(1, 7):
            try:
                cursor.callproc('sp_calculate_efficiency', [sid])
                conn.commit()
            except Exception as e:
                print(f"  [WARN] Analytics for student {sid}: {e}")

        cursor.close()
        conn.close()

    except mysql.connector.Error as e:
        print(f"[ERROR] Failed to seed users: {e}")
        sys.exit(1)

    print("\n" + "="*50)
    print("[OK] Database initialized successfully!")
    print("="*50)
    print("  Default password for ALL accounts: password123")
    print("\n  Sample logins:")
    print("  Student : alice@university.edu  / password123")
    print("  Teacher : jane@university.edu   / password123")
    print("  Admin   : admin@university.edu  / password123")
    print("\n  Run:  python run.py")
    print("  Open: http://localhost:5000")


def _run_schema_python():
    """Fallback: run schema.sql statement-by-statement via Python connector."""
    print("[*] Using Python fallback for schema execution...")
    try:
        conn = mysql.connector.connect(
            host=DB_HOST, port=int(DB_PORT),
            user=DB_USER, password=DB_PASS
        )
        cursor = conn.cursor()

        with open(SCHEMA_FILE, 'r', encoding='utf-8') as f:
            content = f.read()

        # Split by DELIMITER sections
        # Execute everything before first DELIMITER block
        pre_delimiter = content.split('DELIMITER //')[0]
        # Get the stored procs/triggers block
        after_delimiters = content.split('DELIMITER ;')

        # Run pre-delimiter statements
        for stmt in pre_delimiter.split(';'):
            s = stmt.strip()
            if s and not s.startswith('--'):
                try:
                    cursor.execute(s)
                    conn.commit()
                except mysql.connector.Error as e:
                    if e.errno not in (1050, 1007):  # ignore "already exists"
                        print(f"  [WARN] {e.errno}: {str(e)[:80]}")

        # Run DELIMITER blocks (stored procs and triggers)
        # Extract each // delimited block
        import re
        delim_blocks = re.findall(r'DELIMITER //(.+?)DELIMITER ;', content, re.DOTALL)
        for block in delim_blocks:
            # Split on // to get individual routines
            routines = [r.strip() for r in block.split('//') if r.strip() and not r.strip().startswith('--')]
            for routine in routines:
                if routine:
                    try:
                        cursor.execute(routine)
                        conn.commit()
                    except mysql.connector.Error as e:
                        print(f"  [WARN] Routine: {e.errno}: {str(e)[:80]}")

        # Run the post-delimiter seed inserts
        if len(after_delimiters) > 1:
            seed_section = after_delimiters[-1]
            for stmt in seed_section.split(';'):
                s = stmt.strip()
                if s and not s.startswith('--') and not s.startswith('CALL'):
                    try:
                        cursor.execute(s)
                        conn.commit()
                    except mysql.connector.Error as e:
                        if e.errno not in (1062,):  # ignore duplicate entry
                            print(f"  [WARN] Seed: {e.errno}: {str(e)[:80]}")

        cursor.close()
        conn.close()
        print("[OK] Python fallback schema execution complete.")
    except Exception as e:
        print(f"[ERROR] Python fallback failed: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
