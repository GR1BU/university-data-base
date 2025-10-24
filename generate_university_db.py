import os
import sqlite3
import random
from faker import Faker

# === 1. Ініціалізація ===
fake = Faker("uk_UA")
DB_NAME = "university.db"
QUERIES_DIR = "queries"

# === 2. Підготовка ===
os.makedirs(QUERIES_DIR, exist_ok=True)
if os.path.exists(DB_NAME):
    os.remove(DB_NAME)

conn = sqlite3.connect(DB_NAME)
cur = conn.cursor()

# === 3. Створення таблиць ===
cur.executescript("""
DROP TABLE IF EXISTS grades;
DROP TABLE IF EXISTS subjects;
DROP TABLE IF EXISTS students;
DROP TABLE IF EXISTS groups;
DROP TABLE IF EXISTS teachers;

CREATE TABLE groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL
);

CREATE TABLE teachers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL
);

CREATE TABLE students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    group_id INTEGER,
    FOREIGN KEY (group_id) REFERENCES groups (id)
);

CREATE TABLE subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    teacher_id INTEGER,
    FOREIGN KEY (teacher_id) REFERENCES teachers (id)
);

CREATE TABLE grades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER,
    subject_id INTEGER,
    grade INTEGER,
    date_of DATE,
    FOREIGN KEY (student_id) REFERENCES students (id),
    FOREIGN KEY (subject_id) REFERENCES subjects (id)
);
""")

# === 4. Наповнення бази ===
groups = [("Група A",), ("Група B",), ("Група C",)]
cur.executemany("INSERT INTO groups (name) VALUES (?)", groups)

teachers = [(fake.name(),) for _ in range(random.randint(3, 5))]
cur.executemany("INSERT INTO teachers (full_name) VALUES (?)", teachers)

subjects = [(fake.word().capitalize(), random.randint(1, len(teachers))) for _ in range(random.randint(5, 8))]
cur.executemany("INSERT INTO subjects (name, teacher_id) VALUES (?, ?)", subjects)

students = [(fake.name(), random.randint(1, 3)) for _ in range(random.randint(30, 50))]
cur.executemany("INSERT INTO students (full_name, group_id) VALUES (?, ?)", students)

# Додаємо оцінки
for student_id in range(1, len(students) + 1):
    for subject_id in range(1, len(subjects) + 1):
        for _ in range(random.randint(5, 20)):
            grade = random.randint(60, 100)
            date_of = fake.date_between(start_date="-1y", end_date="today")
            cur.execute(
                "INSERT INTO grades (student_id, subject_id, grade, date_of) VALUES (?, ?, ?, ?)",
                (student_id, subject_id, grade, date_of),
            )

conn.commit()
print("✅ База даних 'university.db' створена та заповнена!")

# === 5. Генерація SQL-запитів ===
queries = {
    1: """SELECT s.full_name, ROUND(AVG(g.grade), 2) AS avg_grade
FROM students s
JOIN grades g ON s.id = g.student_id
GROUP BY s.id
ORDER BY avg_grade DESC
LIMIT 5;""",

    2: """SELECT s.full_name, ROUND(AVG(g.grade), 2) AS avg_grade
FROM grades g
JOIN students s ON g.student_id = s.id
JOIN subjects sub ON g.subject_id = sub.id
WHERE sub.name = 'Математика'
GROUP BY s.id
ORDER BY avg_grade DESC
LIMIT 1;""",

    3: """SELECT gr.name AS group_name, ROUND(AVG(g.grade), 2) AS avg_grade
FROM grades g
JOIN students s ON g.student_id = s.id
JOIN groups gr ON s.group_id = gr.id
JOIN subjects sub ON g.subject_id = sub.id
WHERE sub.name = 'Математика'
GROUP BY gr.id;""",

    4: """SELECT ROUND(AVG(grade), 2) AS avg_all FROM grades;""",

    5: """SELECT sub.name
FROM subjects sub
JOIN teachers t ON sub.teacher_id = t.id
WHERE t.full_name = 'Іван Петренко';""",

    6: """SELECT s.full_name
FROM students s
JOIN groups g ON s.group_id = g.id
WHERE g.name = 'Група A';""",

    7: """SELECT s.full_name, g.grade, g.date_of
FROM grades g
JOIN students s ON g.student_id = s.id
JOIN groups gr ON s.group_id = gr.id
JOIN subjects sub ON g.subject_id = sub.id
WHERE gr.name = 'Група A' AND sub.name = 'Математика';""",

    8: """SELECT t.full_name, ROUND(AVG(g.grade), 2) AS avg_teacher
FROM grades g
JOIN subjects sub ON g.subject_id = sub.id
JOIN teachers t ON sub.teacher_id = t.id
WHERE t.full_name = 'Іван Петренко'
GROUP BY t.id;""",

    9: """SELECT DISTINCT sub.name
FROM grades g
JOIN subjects sub ON g.subject_id = sub.id
JOIN students s ON g.student_id = s.id
WHERE s.full_name = 'Олег Коваль';""",

    10: """SELECT DISTINCT sub.name
FROM grades g
JOIN subjects sub ON g.subject_id = sub.id
JOIN teachers t ON sub.teacher_id = t.id
JOIN students s ON g.student_id = s.id
WHERE s.full_name = 'Олег Коваль'
  AND t.full_name = 'Іван Петренко';""",

    11: """SELECT s.full_name, t.full_name, ROUND(AVG(g.grade), 2) AS avg_grade
FROM grades g
JOIN subjects sub ON g.subject_id = sub.id
JOIN teachers t ON sub.teacher_id = t.id
JOIN students s ON g.student_id = s.id
WHERE s.full_name = 'Олег Коваль' AND t.full_name = 'Іван Петренко'
GROUP BY s.id, t.id;""",

    12: """SELECT s.full_name, g.grade, g.date_of
FROM grades g
JOIN students s ON g.student_id = s.id
JOIN groups gr ON s.group_id = gr.id
JOIN subjects sub ON g.subject_id = sub.id
WHERE gr.name = 'Група A'
  AND sub.name = 'Математика'
  AND g.date_of = (
    SELECT MAX(g2.date_of)
    FROM grades g2
    WHERE g2.subject_id = sub.id
  );"""
}

# === 6. Створення файлів .sql ===
for number, sql_text in queries.items():
    file_path = os.path.join(QUERIES_DIR, f"query_{number}.sql")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(sql_text.strip() + "\n")
print(f"✅ Створено {len(queries)} SQL файлів у папці '{QUERIES_DIR}'")

conn.close()
print("🎓 Усе готово! Ви можете запускати SQL-запити у SQLite або через Python.")
