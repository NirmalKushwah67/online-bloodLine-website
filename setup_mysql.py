import os
import sys
import pymysql
from dotenv import load_dotenv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env')

host = os.environ.get('DB_HOST', '127.0.0.1')
port = int(os.environ.get('DB_PORT', 3306))
user = os.environ.get('DB_USER', 'root')
password = os.environ.get('DB_PASSWORD', '')
db_name = os.environ.get('DB_NAME', 'blood_finder_db')

def setup_mysql():
    print(f"Connecting to MySQL at {host}:{port} as user '{user}'...")
    try:
        conn = pymysql.connect(host=host, user=user, password=password, port=port)
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4;")
        print(f"✓ MySQL Database '{db_name}' created / verified successfully!")
        conn.close()
        return True
    except Exception as e:
        print(f"✕ MySQL Connection Error: {e}")
        print("\n--> TIP: Update DB_PASSWORD in your .env file with your local MySQL password.")
        return False

if __name__ == '__main__':
    setup_mysql()
