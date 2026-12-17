-- Схема БД сервиса «Образовательные программы».
-- 7 связанных таблиц: 3 справочника (directions, age_groups, teachers),
-- служебная users (роли) и 3 основных (programs, modules, groups).
-- Читается и выполняется db.py (conn.executescript из этого файла).

CREATE TABLE IF NOT EXISTS directions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS age_groups (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    label   TEXT NOT NULL,
    age_min INTEGER NOT NULL,
    age_max INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS teachers (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name    TEXT NOT NULL,
    direction_id INTEGER NOT NULL,
    FOREIGN KEY (direction_id) REFERENCES directions(id)
);

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    full_name     TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('сотрудник', 'методист')),
    password_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS programs (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    title             TEXT NOT NULL,
    direction_id      INTEGER NOT NULL,
    age_group_id      INTEGER NOT NULL,
    teacher_id        INTEGER NOT NULL,
    hours_per_week    INTEGER NOT NULL,
    study_years       INTEGER NOT NULL,
    annotation        TEXT,
    disk_link         TEXT,
    status            TEXT NOT NULL DEFAULT 'черновик'
                      CHECK (status IN ('черновик','на модерации','на доработке','принята')),
    submitted_by      INTEGER NOT NULL,
    submitted_at      TEXT NOT NULL,
    methodist_comment TEXT,
    reviewed_by       INTEGER,
    reviewed_at       TEXT,
    FOREIGN KEY (direction_id) REFERENCES directions(id),
    FOREIGN KEY (age_group_id) REFERENCES age_groups(id),
    FOREIGN KEY (teacher_id)   REFERENCES teachers(id),
    FOREIGN KEY (submitted_by) REFERENCES users(id),
    FOREIGN KEY (reviewed_by)  REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS modules (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    program_id INTEGER NOT NULL,
    name       TEXT NOT NULL,
    hours      INTEGER NOT NULL,
    position   INTEGER NOT NULL,
    FOREIGN KEY (program_id) REFERENCES programs(id)
);

CREATE TABLE IF NOT EXISTS groups (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    program_id INTEGER NOT NULL,
    name       TEXT NOT NULL,
    study_year INTEGER NOT NULL,
    year       INTEGER NOT NULL,
    FOREIGN KEY (program_id) REFERENCES programs(id)
);