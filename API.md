# db.py
- `hash_pw(password)` — 
- `create_schema(conn)` — 
- `seed(conn)` — 
- `main()` — 

# site_import.py
- `dir_key(title)` — 
- `age_key(title)` — 
- `fetch_page(url)` — 
- `parse_programs(html)` — -> [(название_чистое, url)]
- `slug_persist(title)` — 
- `translit_slug(title)` — 
- `unique_slugs(titles)` — Название -> имя файла (без расширения), уникально: повторы получают _2, _3
- `get_id(conn, table, column, value)` — 
- `ensure_import_user(conn)` — 
- `ensure_direction(conn, name)` — 
- `ensure_teacher(conn, direction_id, direction_name)` — 
- `download(url, dest)` — 
- `main()` — 

# app.py
- `hash_pw(password)` — 
- `user_taken(conn, username)` — 
- `add_account(conn, username, full_name, password, role)` — Добавляет пользователя
- `get_conn()` — 
- `rows_to_dicts(rows)` — Streamlit пиклит опции виджетов, а sqlite3
- `init_state()` — 
- `set_flash(msg, kind)` — Сообщение, которое переживёт st
- `show_flash()` — 
- `pick_row(caption, options, key, fmt)` — Клик по варианту списка → словарь строки (или None)
- `try_login(username, password)` — 
- `logout()` — 
- `prog_label(row)` — 
- `show_program_detail(conn, pid)` — 
- `page_employee_my(conn)` — 
- `page_employee_new(conn)` — 
- `page_employee_modules(conn)` — 
- `page_employee_revision(conn)` — 
- `page_methodist_moderation(conn)` — 
- `page_methodist_all(conn)` — 
- `page_methodist_refs(conn)` — 
- `page_methodist_users(conn)` — Сотрудники: управление учётными записями
- `login_page()` — 
- `main()` — 

