# Схема данных (schema.sql)

7 таблиц: 3 справочника (`directions`, `age_groups`, `teachers`), служебная `users`
(роли) и 3 основных (`programs`, `modules`, `groups`). DDL — `schema.sql`, читается
и выполняется `db.py` (`conn.executescript`).

## `directions` — направления (справочник)
- `id` (PK, autoincrement)
- `name` (TEXT NOT NULL) — «Техническая», «Художественная», …
- `description` (TEXT) — пояснение

## `age_groups` — возрастные группы (справочник)
- `id` (PK)
- `label` (TEXT NOT NULL) — «5–7 лет», «8–10 лет», …
- `age_min` / `age_max` (INTEGER) — границы возраста

## `teachers` — педагоги (справочник)
- `id` (PK)
- `full_name` (TEXT NOT NULL) — ФИО
- `direction_id` (INTEGER NOT NULL) → `directions.id` (FK)

## `users` — учётные записи (роли)
- `id` (PK)
- `username` (TEXT NOT NULL UNIQUE) — логин (хранится без пробелов по краям)
- `full_name` (TEXT NOT NULL)
- `role` (TEXT NOT NULL CHECK IN ('сотрудник','методист'))
- `password_hash` (TEXT NOT NULL) — sha256 от пароля (с .strip())

## `programs` — карточка программы (основная)
- `id` (PK)
- `title` (TEXT NOT NULL) — название
- `direction_id` (FK → directions.id)
- `age_group_id` (FK → age_groups.id)
- `teacher_id` (FK → teachers.id)
- `hours_per_week` (INTEGER) — часов в неделю
- `study_years` (INTEGER) — срок обучения (лет)
- `annotation` (TEXT) — аннотация
- `disk_link` (TEXT) — ссылка на материалы (Яндекс.Диск); пусто, если не прикреплена
- `status` (TEXT CHECK: 'черновик','на модерации','на доработке','принята')
- `submitted_by` (FK → users.id) — автор (сотрудник, кто подал)
- `submitted_at` (TEXT) — дата подачи
- `methodist_comment` (TEXT) — комментарий методиста при возврате
- `reviewed_by` (FK → users.id, NULLable) — методист, что принял/вернул
- `reviewed_at` (TEXT) — дата рассмотрения

## `modules` — учебные модули программы
- `id` (PK)
- `program_id` (FK → programs.id)
- `name` (TEXT) — название модуля
- `hours` (INTEGER) — часы
- `position` (INTEGER) — порядок

## `groups` — учебные группы по программе
- `id` (PK)
- `program_id` (FK → programs.id)
- `name` (TEXT) — название группы
- `study_year` (INTEGER) — год обучения
- `year` (INTEGER) — учебный год

## Связи (FK)
- programs.direction_id → directions.id
- programs.age_group_id → age_groups.id
- programs.teacher_id → teachers.id
- programs.submitted_by → users.id (автор)
- programs.reviewed_by → users.id (методист, что принял/вернул)
- modules.program_id → programs.id
- groups.program_id → programs.id
- teachers.direction_id → directions.id

## Течение статуса (для практики)
черновик → «на модерации» → «принята» ИЛИ «на доработке» → снова «на модерации» → …
Программа никогда не удаляется — меняется только статус (soft-delete по статусу).
