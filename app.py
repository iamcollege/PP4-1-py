"""Локальный сервис «Образовательные программы» для методиста и сотрудников.

Роли:
  сотрудник  — заполняет карточку программы и отправляет её на модерацию,
               правит после возврата.
  методист   — видит всё, что «на модерации»: принимает без комментария
               либо возвращает с комментарием. Программа всегда остаётся в сервисе.

Запуск:  streamlit run app.py
База:    dop.db (создаётся заранее через python3 db.py, рядом с этим файлом)
"""

import hashlib
import os
import sqlite3
from datetime import date
from pathlib import Path
from typing import Optional

import streamlit as st

DB_PATH = Path(os.environ.get("DB_PATH", (Path(__file__).parent / "dop.db")))

STATUSES = ("черновик", "на модерации", "на доработке", "принята")


def hash_pw(password: str) -> str:
    return hashlib.sha256(password.strip().encode("utf-8")).hexdigest()


def user_taken(conn: sqlite3.Connection, username: str) -> bool:
    return conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone() is not None


def add_account(conn: sqlite3.Connection, username: str, full_name: str, password: str,
                role: str) -> Optional[str]:
    """Добавляет пользователя. Возвращает None при успехе или строку ошибки.
    Роль 'методист' здесь не проверяется — этот путь вызывается только из
    раздела «Сотрудники», который виден лишь методисту (см. page_methodist_users)."""
    uname = username.strip() if username else ""
    fname = full_name.strip() if full_name else ""
    pw = password.strip() if password else ""
    if not uname or not fname or not pw:
        return "Заполните все поля."
    if user_taken(conn, uname):
        return "Логин уже занят."
    if role not in ("сотрудник", "методист"):
        return "Недопустимая роль."
    conn.execute(
        "INSERT INTO users (username, full_name, role, password_hash) VALUES (?, ?, ?, ?)",
        (uname, fname, role, hash_pw(pw)),
    )
    conn.commit()
    return None


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def rows_to_dicts(rows) -> list:
    """Streamlit пиклит опции виджетов, а sqlite3.Row не пиклится.
    Все списки, что идут в st.selectbox/st.dataframe, гоняем в словари."""
    return [dict(r) for r in rows]


def init_state() -> None:
    defaults = {
        "logged_in": False,
        "user_id": None,
        "username": "",
        "full_name": "",
        "role": "",
        "flash": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def set_flash(msg: str, kind: str = "success") -> None:
    """Сообщение, которое переживёт st.rerun: показываем на следующем прогоне."""
    st.session_state.flash = (kind, msg)


def show_flash() -> None:
    f = st.session_state.get("flash")
    if f:
        kind, msg = f
        (st.success if kind == "success" else st.info if kind == "info" else st.error)(msg)
        st.session_state.flash = None


def pick_row(caption: str, options: list, key: str, fmt=lambda r: r.get("Программа", str(r))):
    """Клик по варианту списка → словарь строки (или None). До Streamlit 1.36
    выделение строк в st.dataframe не поддерживается, используем st.selectbox."""
    if not options:
        return None
    return st.selectbox(caption, options=options, format_func=fmt, key=key)


def try_login(username: str, password: str) -> bool:
    uname = username.strip() if username else ""
    pw = password.strip() if password else ""
    row = get_conn().execute(
        "SELECT id, username, full_name, role, password_hash FROM users WHERE username = ?",
        (uname,),
    ).fetchone()
    if row is None:
        return False
    if row["password_hash"] != hash_pw(pw):
        return False
    st.session_state.logged_in = True
    st.session_state.user_id = row["id"]
    st.session_state.username = row["username"]
    st.session_state.full_name = row["full_name"]
    st.session_state.role = row["role"]
    return True


def logout() -> None:
    for k in ("logged_in", "user_id", "username", "full_name", "role"):
        del st.session_state[k]
    st.rerun()


def prog_label(row: sqlite3.Row) -> str:
    link = "  " if row["disk_link"] else " (нет ссылки)"
    return f"[{row['id']}] {row['title']} — {row['status']}{link}"


def show_program_detail(conn: sqlite3.Connection, pid: int) -> None:
    p = conn.execute(
        """SELECT p.*, d.name AS direction, a.label AS age, t.full_name AS teacher,
                  u.full_name AS author
           FROM programs p
           JOIN directions d ON d.id = p.direction_id
           JOIN age_groups a ON a.id = p.age_group_id
           JOIN teachers t ON t.id = p.teacher_id
           JOIN users u ON u.id = p.submitted_by
           WHERE p.id = ?""",
        (pid,),
    ).fetchone()
    if p is None:
        st.warning("Программа не найдена.")
        return

    st.subheader(p["title"])
    st.caption(f"Направление: {p['direction']}  ·  Возраст: {p['age']}  ·  "
               f"Педагог: {p['teacher']}")
    st.markdown(f"Часов в неделю: **{p['hours_per_week']}**  ·  "
                f"Срок обучения: **{p['study_years']} г.**  ·  "
                f"Автор: {p['author']} ({p['submitted_at']})")
    st.markdown(f"Статус: **{p['status']}**")
    if p["annotation"]:
        st.markdown(f"Аннотация: _{p['annotation']}_")
    if p["disk_link"]:
        st.markdown(f"Материалы: [открыть на Яндекс.Диске]({p['disk_link']})")
    else:
        st.info("Ссылка на материалы не прикреплена.")

    can_edit = (st.session_state.role == "методист") or (
        st.session_state.role == "сотрудник" and p["submitted_by"] == st.session_state.user_id
    )
    if can_edit:
        new_link = st.text_input("Ссылка на материалы (сохранить в базу)",
                                 value=p["disk_link"] or "", key=f"link_{pid}")
        if st.button("Сохранить ссылку", key=f"save_link_{pid}"):
            conn.execute("UPDATE programs SET disk_link = ? WHERE id = ?", (new_link.strip(), pid))
            conn.commit()
            set_flash("Ссылка на материалы сохранена в базе.")
            st.rerun()

    mods = conn.execute(
        "SELECT name, hours, position FROM modules WHERE program_id = ? ORDER BY position",
        (pid,),
    ).fetchall()
    if mods:
        total = sum(m["hours"] for m in mods)
        st.markdown("**Учебные модули:** " +
                    "; ".join(f"{m['position']}. {m['name']} ({m['hours']} ч.)" for m in mods) +
                    f" — всего {total} ч.")
    else:
        st.markdown("**Учебные модули:** ещё не добавлены.")

    if p["methodist_comment"]:
        st.warning(f"Комментарий методиста: «{p['methodist_comment']}»")


def page_employee_my(conn: sqlite3.Connection) -> None:
    st.header("Мои программы")
    rows = conn.execute(
        """SELECT p.id, p.title, p.status, p.disk_link, p.submitted_at,
                  d.name AS direction
           FROM programs p JOIN directions d ON d.id = p.direction_id
           WHERE p.submitted_by = ?
           ORDER BY p.submitted_at DESC""",
        (st.session_state.user_id,),
    ).fetchall()
    if not rows:
        st.info("Пока нет ни одной программы.")
        return
    st.dataframe([{"№": r["id"], "Программа": r["title"], "Направление": r["direction"],
                   "Статус": r["status"], "Ссылка на диск": r["disk_link"] or "—",
                   "Отправлена": r["submitted_at"]} for r in rows],
                 use_container_width=True, hide_index=True)

    sel = pick_row("Выберите программу, чтобы открыть карточку",
                   rows_to_dicts(rows), "my_sel", fmt=prog_label)
    if sel:
        show_program_detail(conn, sel["id"])


def page_employee_new(conn: sqlite3.Connection) -> None:
    st.header("Новая образовательная программа")
    with st.form("new_prog"):
        title = st.text_input("Название программы *")
        direction = st.selectbox("Направление *",
                                 options=rows_to_dicts(conn.execute("SELECT id, name FROM directions ORDER BY name").fetchall()),
                                 format_func=lambda r: r["name"])
        age = st.selectbox("Возрастная группа *",
                           options=rows_to_dicts(conn.execute("SELECT id, label FROM age_groups ORDER BY age_min").fetchall()),
                           format_func=lambda r: r["label"])
        teacher = st.selectbox("Педагог *",
                               options=rows_to_dicts(conn.execute("SELECT t.id, t.full_name, d.name AS dn FROM teachers t "
                                                    "JOIN directions d ON d.id = t.direction_id ORDER BY t.full_name").fetchall()),
                               format_func=lambda r: f"{r['full_name']} ({r['dn']})")
        hours = st.number_input("Часов в неделю *", 1, 12, 2)
        years = st.number_input("Срок обучения, лет *", 1, 4, 1)
        annotation = st.text_area("Аннотация (кратко о программе)")
        disk_link = st.text_input("Ссылка на материалы", placeholder="https://disk.yandex.ru/d/...")

        n_modules = st.number_input("Модулей в программе (заполнить сейчас)", 0, 6, 0)
        module_names, module_hours = [], []
        for i in range(int(n_modules)):
            c1, c2 = st.columns([3, 1])
            module_names.append(c1.text_input(f"Модуль {i + 1}: название", key=f"mname_{i}"))
            module_hours.append(c2.number_input("часы", 1, 200, 4, key=f"mhrs_{i}"))

        save_draft = st.form_submit_button("Сохранить как черновик")
        send_mod = st.form_submit_button("Отправить на модерацию")

    if save_draft or send_mod:
        if not title.strip():
            st.error("Укажите название программы.")
            return
        if send_mod and not disk_link.strip():
            st.error("Чтобы отправить на модерацию, прикрепите ссылку на материалы.")
            return
        status = "черновик" if save_draft else "на модерации"
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO programs
                   (title, direction_id, age_group_id, teacher_id, hours_per_week,
                    study_years, annotation, disk_link, status, submitted_by, submitted_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, date('now'))""",
            (title.strip(), direction["id"], age["id"], teacher["id"], int(hours),
             int(years), annotation.strip(), disk_link.strip(), status, st.session_state.user_id),
        )
        pid = cur.lastrowid
        for i in range(int(n_modules)):
            if module_names[i].strip():
                cur.execute(
                    """INSERT INTO modules (program_id, name, hours, position)
                       VALUES (?, ?, ?, ?)""",
                    (pid, module_names[i].strip(), int(module_hours[i]), i + 1),
                )
        conn.commit()
        set_flash(f"Программа сохранена со статусом «{status}» (id {pid}).")
        st.rerun()


def page_employee_modules(conn: sqlite3.Connection) -> None:
    st.header("Учебные модули моих программ")
    mine = conn.execute(
        "SELECT id, title FROM programs WHERE submitted_by = ? ORDER BY title",
        (st.session_state.user_id,),
    ).fetchall()
    if not mine:
        st.info("Сначала создайте хотя бы одну программу.")
        return

    sel = st.selectbox("Программа", options=rows_to_dicts(mine), format_func=lambda r: r["title"], key="mod_prog")
    existing = conn.execute(
        "SELECT name, hours, position FROM modules WHERE program_id = ? ORDER BY position",
        (sel["id"],),
    ).fetchall()
    if existing:
        total = sum(r["hours"] for r in existing)
        st.dataframe([{"№": r["position"], "Модуль": r["name"], "Часы": r["hours"]} for r in existing],
                     use_container_width=True, hide_index=True)
        st.caption(f"Итого часов по модулям: {total}")
    else:
        st.info("Модулей пока нет.")

    with st.form("add_mod"):
        mname = st.text_input("Название модуля *")
        mhours = st.number_input("Часы *", 1, 200, 4)
        add = st.form_submit_button("Добавить модуль")
    if add:
        if not mname.strip():
            st.error("Введите название модуля.")
        else:
            nxt = conn.execute("SELECT COALESCE(MAX(position), 0) + 1 FROM modules WHERE program_id = ?",
                               (sel["id"],)).fetchone()[0]
            conn.execute("INSERT INTO modules (program_id, name, hours, position) VALUES (?, ?, ?, ?)",
                         (sel["id"], mname.strip(), int(mhours), nxt))
            conn.commit()
            set_flash("Модуль добавлен.")
            st.rerun()


def page_employee_revision(conn: sqlite3.Connection) -> None:
    st.header("Программы на доработке")
    rows = conn.execute(
        """SELECT p.id, p.title, p.methodist_comment, p.submitted_at
           FROM programs p
           WHERE p.submitted_by = ? AND p.status = 'на доработке'
           ORDER BY p.submitted_at DESC""",
        (st.session_state.user_id,),
    ).fetchall()
    if not rows:
        st.info("Возвращённых на доработку программ нет.")
        return

    choice = st.selectbox("Программа", options=rows_to_dicts(rows), format_func=lambda r: r["title"], key="rev_select")
    if choice is not None:
        st.markdown(f"**Комментарий методиста:** «{choice['methodist_comment'] or '—'}»")
        if st.button("Отправить повторно на модерацию"):
            conn.execute(
                "UPDATE programs SET status = 'на модерации', reviewed_by = NULL, reviewed_at = NULL WHERE id = ?",
                (choice["id"],),
            )
            conn.commit()
            set_flash("Программа снова «на модерации».")
            st.rerun()


def page_methodist_moderation(conn: sqlite3.Connection) -> None:
    st.header("Модерация: программы «на модерации»")
    rows = conn.execute(
        """SELECT p.id, p.title, p.disk_link, p.submitted_at, p.annotation,
                  d.name AS direction, a.label AS age, t.full_name AS teacher,
                  u.full_name AS author
           FROM programs p
           JOIN directions d ON d.id = p.direction_id
           JOIN age_groups a ON a.id = p.age_group_id
           JOIN teachers t ON t.id = p.teacher_id
           JOIN users u ON u.id = p.submitted_by
           WHERE p.status = 'на модерации'
           ORDER BY p.submitted_at""",
    ).fetchall()
    if not rows:
        st.success("Программ на модерации сейчас нет.")
        return

    sel = pick_row("Программа на модерации",
                   rows_to_dicts(rows), "mod_queue", fmt=lambda r: r["title"])
    if sel is None:
        return
    pid = sel["id"]
    show_program_detail(conn, pid)

    comment = st.text_area("Комментарий методиста (для возврата на доработку)",
                           placeholder="Что поправить сотруднику...")

    c1, c2 = st.columns(2)
    if c1.button("✅ Принять без комментария", type="primary"):
        conn.execute(
            """UPDATE programs SET status = 'принята', methodist_comment = NULL,
                  reviewed_by = ?, reviewed_at = date('now') WHERE id = ?""",
            (st.session_state.user_id, pid),
        )
        conn.commit()
        set_flash(f"Программа [{pid}] принята. Она остаётся в сервисе со статусом «принята».")
        st.rerun()

    if c2.button("↩ Вернуть с комментарием"):
        if not comment.strip():
            st.error("Напишите комментарий — иначе сотруднику нечего исправлять.")
        else:
            conn.execute(
                """UPDATE programs SET status = 'на доработке', methodist_comment = ?,
                      reviewed_by = ?, reviewed_at = date('now') WHERE id = ?""",
                (comment.strip(), st.session_state.user_id, pid),
            )
            conn.commit()
            set_flash(f"Программа [{pid}] возвращена сотруднику с комментарием.")
            st.rerun()


def page_methodist_all(conn: sqlite3.Connection) -> None:
    st.header("Все программы в сервисе")
    status_filter = st.selectbox("Фильтр по статусу", options=("Все",) + STATUSES)
    rows = conn.execute(
        """SELECT p.id, p.title, p.status, p.disk_link, p.submitted_at, p.reviewed_at,
                  d.name AS direction, a.label AS age, t.full_name AS teacher, u.full_name AS author
           FROM programs p
           JOIN directions d ON d.id = p.direction_id
           JOIN age_groups a ON a.id = p.age_group_id
           JOIN teachers t ON t.id = p.teacher_id
           JOIN users u ON u.id = p.submitted_by
           ORDER BY p.submitted_at DESC"""
    ).fetchall()
    data = [{"№": r["id"], "Программа": r["title"], "Направление": r["direction"],
             "Возраст": r["age"], "Педагог": r["teacher"], "Автор": r["author"],
             "Статус": r["status"], "Диск": r["disk_link"] or "—",
             "Отправлена": r["submitted_at"], "Рассмотрена": r["reviewed_at"] or "—"} for r in rows]
    if status_filter != "Все":
        data = [d for d in data if d["Статус"] == status_filter]
    if data:
        sel = pick_row("Кликните программу, чтобы открыть карточку", data, "all_sel")
        st.caption(f"Итого: {len(data)} программ. Все остаются в сервисе — меняется только статус.")
        if sel:
            st.markdown("---")
            show_program_detail(conn, sel["№"])
    else:
        st.info("Программ с таким статусом нет.")


def page_methodist_refs(conn: sqlite3.Connection) -> None:
    st.header("Справочники")
    tab1, tab2, tab3 = st.tabs(["Направления", "Возрастные группы", "Педагоги"])

    with tab1:
        rows = conn.execute("SELECT id, name, description FROM directions ORDER BY name").fetchall()
        st.dataframe([{"№": r["id"], "Направление": r["name"], "Описание": r["description"] or ""} for r in rows],
                     use_container_width=True, hide_index=True)
        with st.form("add_dir"):
            name = st.text_input("Новое направление")
            desc = st.text_input("Описание")
            if st.form_submit_button("Добавить направление"):
                if name.strip():
                    conn.execute("INSERT INTO directions (name, description) VALUES (?, ?)", (name.strip(), desc.strip()))
                    conn.commit()
                    set_flash("Добавлено.")
                    st.rerun()
                else:
                    st.error("Укажите название направления.")

    with tab2:
        rows = conn.execute("SELECT id, label, age_min, age_max FROM age_groups ORDER BY age_min").fetchall()
        st.dataframe([{"№": r["id"], "Группа": r["label"], "от": r["age_min"], "до": r["age_max"]} for r in rows],
                     use_container_width=True, hide_index=True)

    with tab3:
        rows = conn.execute(
            "SELECT t.id, t.full_name, d.name AS dn FROM teachers t JOIN directions d ON d.id = t.direction_id ORDER BY t.full_name"
        ).fetchall()
        st.dataframe([{"№": r["id"], "Педагог": r["full_name"], "Направление": r["dn"]} for r in rows],
                     use_container_width=True, hide_index=True)
        with st.form("add_teacher"):
            tname = st.text_input("ФИО педагога")
            tdir = st.selectbox("Направление", options=rows_to_dicts(conn.execute("SELECT id, name FROM directions ORDER BY name").fetchall()),
                                format_func=lambda r: r["name"])
            if st.form_submit_button("Добавить педагога"):
                if tname.strip():
                    conn.execute("INSERT INTO teachers (full_name, direction_id) VALUES (?, ?)", (tname.strip(), tdir["id"]))
                    conn.commit()
                    set_flash("Добавлен.")
                    st.rerun()
                else:
                    st.error("Укажите ФИО.")


def page_methodist_users(conn: sqlite3.Connection) -> None:
    """Сотрудники: управление учётными записями."""
    st.header("Сотрудники")
    st.caption("Список учётных записей и добавление новых.")
    users = conn.execute("SELECT id, username, full_name, role FROM users ORDER BY role, username").fetchall()
    st.dataframe([{"№": r["id"], "Логин": r["username"], "ФИО": r["full_name"], "Роль": r["role"]} for r in users],
                 use_container_width=True, hide_index=True)
    st.markdown("---")
    with st.form("add_user"):
        a_username = st.text_input("Логин (новый)")
        a_full = st.text_input("ФИО полностью")
        a_pw = st.text_input("Пароль", type="password")
        a_role = st.selectbox("Роль", options=("сотрудник", "методист"))
        if st.form_submit_button("Добавить сотрудника"):
            err = add_account(conn, a_username, a_full, a_pw, a_role)
            if err is None:
                set_flash(f"Добавлен: {a_username.strip()} ({a_role}).")
                st.rerun()
            else:
                st.error(err)


def login_page() -> None:
    st.title("📘 Сервис «Образовательные программы»")
    st.caption("Учреждение дополнительного образования · методист и сотрудники")
    with st.form("login"):
        username = st.text_input("Логин")
        password = st.text_input("Пароль", type="password")
        if st.form_submit_button("Войти"):
            if try_login(username, password):
                st.rerun()
            else:
                st.error("Неверный логин или пароль.")
    st.markdown("---")
    st.subheader("Регистрация нового сотрудника (педагога)")
    with st.form("register"):
        r_username = st.text_input("Придумайте логин")
        r_full = st.text_input("ФИО полностью")
        r_pw = st.text_input("Пароль", type="password")
        r_pw2 = st.text_input("Пароль ещё раз", type="password")
        if st.form_submit_button("Зарегистрироваться"):
            if r_pw != r_pw2:
                st.error("Пароли не совпадают.")
            else:
                err = add_account(get_conn(), r_username, r_full, r_pw, "сотрудник")
                if err is None:
                    st.success(f"Регистрация успешна: логин «{r_username.strip()}» (сотрудник). Теперь войдите.")
                else:
                    st.error(err)
    st.info("Это локальный учебный сервис для практики: вход по ролям, карточка программы, "
            "маршрут согласования «на модерации → принята / на доработке», управление сотрудниками.")


def main() -> None:
    st.set_page_config(page_title="Образовательные программы", page_icon="📘", layout="wide")
    init_state()
    if not st.session_state.logged_in:
        login_page()
        return

    conn = get_conn()

    st.sidebar.title("Сервис")
    st.sidebar.markdown(f"👤 **{st.session_state.full_name}**")
    st.sidebar.markdown(f"Роль: **{st.session_state.role}**")
    if st.sidebar.button("Выйти"):
        logout()

    if st.session_state.role == "сотрудник":
        pages = {
            "Мои программы": page_employee_my,
            "Новая программа": page_employee_new,
            "Учебные модули": page_employee_modules,
            "На доработке": page_employee_revision,
        }
    else:
        pages = {
            "На модерации": page_methodist_moderation,
            "Все программы": page_methodist_all,
            "Справочники": page_methodist_refs,
            "Сотрудники": page_methodist_users,
        }

    page_name = st.sidebar.radio("Раздел", list(pages.keys()))
    st.sidebar.markdown("---")
    st.sidebar.caption("Программа всегда остаётся в сервисе: «черновик → на модерации → принята / на доработке».")
    show_flash()
    pages[page_name](conn)


if __name__ == "__main__":
    main()