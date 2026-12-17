# Кратко: что делает каждая def в каждом .py

## `db.py`

- **`hash_pw(password)`** — sha256-хеш пароля (с .strip())
- **`create_schema(conn)`** — читает schema.sql и выполняет (IF NOT EXISTS)
- **`seed(conn)`** — наполняет справочники/пользователей/педагогов; программы — только site_import
- **`main()`** — точка входа: создаёт/открывает dop.db, схему, сид-данные, печатает счётчики

## `site_import.py`

- **`dir_key(title)`** — эвристика: ключ направления/возраста по названию (для импорта)
- **`age_key(title)`** — эвристика: ключ направления/возраста по названию (для импорта)
- **`fetch_page(url)`** — GET страницы ucoz (UA-заголовок, utf-8)
- **`parse_programs(html)`** — -> [(название_чистое, url)]
- **`slug_persist(title)`** — 
- **`translit_slug(title)`** — транслит-имя файла из названия, уникальное (повторы _2,_3)
- **`unique_slugs(titles)`** — Название -> имя файла (без расширения), уникально: повторы получают _2, _3
- **`get_id(conn, table, column, value)`** — SELECT id по значению колонки (или None)
- **`ensure_import_user(conn)`** — пользователь import (автор импортированных), создаёт при отсутствии
- **`ensure_direction(conn, name)`** — направление по имени (создаёт при отсутствии), возвращает id
- **`ensure_teacher(conn, direction_id, direction_name)`** — «Педагог направления …» (создаёт при отсутствии), возвращает id
- **`download(url, dest)`** — скачивание PDF в program_files/ (пропускает <2КБ, 404 → False)
- **`main()`** — точка входа: создаёт/открывает dop.db, схему, сид-данные, печатает счётчики

## `app.py`

- **`hash_pw(password)`** — sha256-хеш пароля (с .strip())
- **`user_taken(conn, username)`** — проверка занятости логина
- **`add_account(conn, username, full_name, password, role)`** — Добавляет пользователя
- **`get_conn()`** — соединение с dop.db (PRAGMA foreign_keys, row_factory=dict)
- **`rows_to_dicts(rows)`** — Streamlit пиклит опции виджетов, а sqlite3
- **`init_state()`** — инициализация session_state (роль/пользователь)
- **`set_flash(msg, kind)`** — Сообщение, которое переживёт st
- **`show_flash()`** — flash-сообщение, пережившее st.rerun
- **`pick_row(caption, options, key, fmt)`** — Клик по варианту списка → словарь строки (или None)
- **`try_login(username, password)`** — вход: тримит логин/пароль, сверка sha256, заполняет session_state
- **`logout()`** — выход: чистит session_state, rerun
- **`prog_label(row)`** — подпись программы в списках (id, название, статус, пометка про ссылку)
- **`show_program_detail(conn, pid)`** — карточка программы; у методиста/своих — поле «Ссылка на материалы» + сохранение
- **`page_employee_my(conn)`** — «Мои программы» сотрудника: список, фильтр, карточка по клику
- **`page_employee_new(conn)`** — форма создания программы (карточка + модули), статусы черновик/на модерации
- **`page_employee_modules(conn)`** — учебные модули своих программ (добавление/список)
- **`page_employee_revision(conn)`** — «На доработке»: комментарий методиста, повторная отправка
- **`page_methodist_moderation(conn)`** — «На модерации»: принять без комментария / вернуть с комментарием
- **`page_methodist_all(conn)`** — «Все программы»: фильтр по статусу, карточка по клику
- **`page_methodist_refs(conn)`** — «Справочники»: направления, возрастные группы, педагоги (добавление)
- **`page_methodist_users(conn)`** — Сотрудники: управление учётными записями
- **`login_page()`** — экран входа + регистрация сотрудника (трим полей)
- **`main()`** — точка входа: создаёт/открывает dop.db, схему, сид-данные, печатает счётчики
