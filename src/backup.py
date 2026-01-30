import os
import subprocess
from datetime import datetime

def create_dump():
    filename = f"dump_{datetime.now().strftime('%Y-%m-%d_%H-%M')}.sql"
    dump_path = os.path.join("dumps", filename)
    
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    db_name = os.getenv("DB_NAME")
    host = os.getenv("DB_HOST")

    print(f"Початок створення дампу: {filename}...")
    os.environ['PGPASSWORD'] = password
    
    try:
        command = [
            'pg_dump',
            '-h', host,
            '-U', user,
            '-d', db_name,
            '-f', dump_path
        ]
        subprocess.run(command, check=True)
        print(f"Дамп успішно створено за шляхом: {dump_path}")
    except Exception as e:
        print(f"Помилка при створенні дампу: {e}")