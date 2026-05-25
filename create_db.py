import sqlite3
from pathlib import Path

# Создайте папку data, если её нет
Path("data").mkdir(exist_ok=True)

# Подключитесь к базе (она создастся автоматически)
conn = sqlite3.connect("data/greenhouse.db")
cursor = conn.cursor()

# Создайте таблицу sensors
cursor.execute('''
    CREATE TABLE IF NOT EXISTS sensors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        device TEXT NOT NULL,
        temperature REAL,
        humidity REAL,
        soil_moisture REAL,
        light REAL,
        co2 INTEGER,
        pump INTEGER,
        fan INTEGER,
        vent INTEGER,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
''')

# Создайте таблицу commands С правильной структурой
cursor.execute('''
    CREATE TABLE IF NOT EXISTS commands (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        device TEXT NOT NULL,
        command TEXT NOT NULL,
        done INTEGER DEFAULT 0,
        created DATETIME DEFAULT CURRENT_TIMESTAMP
    )
''')

conn.commit()
conn.close()

print("✓ База данных создана успешно!")
print("✓ Путь: data/greenhouse.db")