"""Создание БД сервиса «Образовательные программы» (методист + сотрудник).

Схема (7 связанных таблиц):
  справочники: directions, age_groups, teachers
  служебная:   users (роли: сотрудник / методист)
  основные:    programs (карточка + статус + ссылка на Я.Диск + комментарий),
               modules  (учебные модули программы),
               groups   (учебные группы по программе)

Запуск:  python3 db.py
Создаёт dop.db рядом с этим файлом и наполняет примером данных + тестовыми
пользователями (пароли в README).
"""

import hashlib
import os
import sqlite3
from pathlib import Path

DB_PATH = Path(os.environ.get("DB_PATH", (Path(__file__).parent / "dop.db")))

STATUSES = ("черновик", "на модерации", "на доработке", "принята")

DIRECTIONS = [
    ("Техническая", "Робототехника, программирование, конструирование"),
    ("Художественная", "ИЗО, дизайн, декоративно-прикладное творчество"),
    ("Физкультурно-спортивная", "ОФП, игровые виды спорта"),
    ("Естественно-научная", "Экология, исследовательские проекты"),
    ("Социально-гуманитарная", "Журналистика, театр, педагогика"),
]

AGE_GROUPS = [
    ("5–7 лет", 5, 7),
    ("8–10 лет", 8, 10),
    ("11–13 лет", 11, 13),
    ("14–17 лет", 14, 17),
]

TEACHERS = [
    # ФИО педагога (список «Педагогический состав» РЦДО, org3038.aredu.ru ...TYPE=kadri)
    # направление (id: 1 Техническая, 2 Художественная, 3 Физкультурно-спортивная,
    # 4 Естественно-научная, 5 Социально-гуманитарная) — условно, по профилю.
    ("Ваганова Ольга Юрьевна", 5),
    ("Воропаева Наталья Аркадьевна", 5),
    ("Губинская Анастасия Романовна", 2),
    ("Ермолина Лариса Владимировна", 5),
    ("Зарубина Юлия Васильевна", 5),
    ("Перцева Елена Владимировна", 2),
    ("Плотникова Кристина Романовна", 1),
    ("Рачинская Маргарита Евгеньевна", 1),
    ("Хламова Ольга Васильевна", 2),
    ("Черепенко Роман Валентинович", 1),
    ("Шергина Ирина Геннадьевна", 1),
]

USERS = [
    # username, full_name, role, password (в БД кладётся sha256)
    ("s_ivanova", "Иванова Анна (сотрудник)", "сотрудник", "JLpt5ixa"),
    ("s_petrov", "Петров Денис (сотрудник)", "сотрудник", "JLpt5ixa"),
    ("m_sokolova", "Соколова Мария (методист)", "методист", "JLpt5ixa"),
    # педагоги из дампа kadri — сотрудники с логином = фамилия транслитом
    ("vaganova", "Ваганова Ольга Юрьевна", "сотрудник", "JLpt5ixa"),
    ("voropaeva", "Воропаева Наталья Аркадьевна", "сотрудник", "JLpt5ixa"),
    ("gubinskaya", "Губинская Анастасия Романовна", "сотрудник", "JLpt5ixa"),
    ("ermolina", "Ермолина Лариса Владимировна", "сотрудник", "JLpt5ixa"),
    ("zarubina", "Зарубина Юлия Васильевна", "сотрудник", "JLpt5ixa"),
    ("pertseva", "Перцева Елена Владимировна", "сотрудник", "JLpt5ixa"),
    ("plotnikova", "Плотникова Кристина Романовна", "сотрудник", "JLpt5ixa"),
    ("rachinskaya", "Рачинская Маргарита Евгеньевна", "сотрудник", "JLpt5ixa"),
    ("khlamova", "Хламова Ольга Васильевна", "сотрудник", "JLpt5ixa"),
    ("cherepenko", "Черепенко Роман Валентинович", "сотрудник", "JLpt5ixa"),
    ("shergina", "Шергина Ирина Геннадьевна", "сотрудник", "JLpt5ixa"),
]

PROGRAMS = []  # в базе только программы с сайта (добавляет site_import.py)

MODULES = []   # модули заводит сотрудник в приложении

GROUPS = []    # группы заводит сотрудник в приложении


def hash_pw(password: str) -> str:
    return hashlib.sha256(password.strip().encode("utf-8")).hexdigest()


def create_schema(conn: sqlite3.Connection) -> None:
    schema_sql = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    conn.executescript(schema_sql)


def seed(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] != 0:
        return  # данные уже есть

    cur.executemany("INSERT INTO directions (name, description) VALUES (?, ?)", DIRECTIONS)
    cur.executemany("INSERT INTO age_groups (label, age_min, age_max) VALUES (?, ?, ?)", AGE_GROUPS)
    cur.executemany("INSERT INTO teachers (full_name, direction_id) VALUES (?, ?)", TEACHERS)
    cur.executemany(
        "INSERT INTO users (username, full_name, role, password_hash) VALUES (?, ?, ?, ?)",
        [(u, n, r, hash_pw(p)) for u, n, r, p in USERS],
    )

    # пользователи уже вставлены, username -> id
    uid = {row[0]: row[1] for row in cur.execute("SELECT username, id FROM users").fetchall()}
    pid = None

    for title, did, agid, tid, hpw, syr, ann, link, status, user in PROGRAMS:
        cur.execute(
            """INSERT INTO programs
                   (title, direction_id, age_group_id, teacher_id, hours_per_week,
                    study_years, annotation, disk_link, status, submitted_by,
                    submitted_at, methodist_comment)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, date('now'), ?)""",
            (title, did, agid, tid, hpw, syr, ann, link, status, uid[user],
             "Первый вариант карточки. Пожалуйста, посмотрите." if status == "на доработке" else None),
        )

    # модули и группы привязываем по названию программы (из сид-данных)
    title_to_id = {row[0]: row[1] for row in cur.execute("SELECT title, id FROM programs").fetchall()}

    for ptitle, name, hours, pos in MODULES:
        cur.execute(
            "INSERT INTO modules (program_id, name, hours, position) VALUES (?, ?, ?, ?)",
            (title_to_id[ptitle], name, hours, pos),
        )
    for ptitle, gname, syear, year in GROUPS:
        cur.execute(
            "INSERT INTO groups (program_id, name, study_year, year) VALUES (?, ?, ?, ?)",
            (title_to_id[ptitle], gname, syear, year),
        )

    conn.commit()


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        create_schema(conn)
        seed(conn)
        print(f"База создана: {DB_PATH}")
        for t in ("directions", "age_groups", "teachers", "users",
                  "programs", "modules", "groups"):
            print(f"  {t}: {conn.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]} строк")
        print("Тестовые логины (пароль JLpt5ixa у всех):")
        for row in conn.execute("SELECT username, full_name, role FROM users ORDER BY role, username"):
            print(f"  {row[0]:14} {row[1]:34} {row[2]}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()