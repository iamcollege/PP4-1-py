"""Одноразовый импорт образовательных программ с сайта РЦДО (nyandomik.ucoz.ru).

Сам парсит страницу «Объединения до 2023 года» (раздел «Реализуемые ... программы
на 2022-2023 уч.год»), качает PDF в program_files/<NN>.pdf и вставляет программы в
dop.db. Существующие программы (с прошлой попытки) удаляются заранее — в базе
должны остаться ТОЛЬКО программы с сайта.

Правила подстановки справочников (приблизительно, для демонстрации методкабинета):
  - направление: волейбол/футбол/самбо -> физкультурно-спортивная,
                 тех-ключи (информатика/3d/медиашкола/арифметика/каллиграфия/
                 экономика/эрудит/безопасность/издательская/логоритмика) -> техническая,
                 иначе -> художественная;
  - возраст: «малышей» -> 5–7 лет, иначе -> 8–10 лет;
  - педагог: «Педагог направления <X>», создаётся при отсутствии;
  - автор: import (сотрудник, создаётся при отсутствии), статус «принята»,
    проверено методистом m_sokolova (id 3).
Ссылка на Яндекс.Диск пустая — заполнят позже.

Запуск:  python3 site_import.py   (из папки programmy; интернет нужен для парса и скачивания)
"""

import html as htmlmod
import hashlib
import os
import re
import sqlite3
import urllib.request
from pathlib import Path
from typing import Optional

BASE = Path(__file__).parent
DB_PATH = Path(os.environ.get("DB_PATH", BASE / "dop.db"))
FILES_DIR = BASE / "program_files"
PAGE_URL = "https://nyandomik.ucoz.ru/index/obedinenija/0-74"
MARKER = "Реализуемые дополнительные"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/126 Safari/537.36"}

DIR_BY_KEY = {"sport": "Физкультурно-спортивная", "tech": "Техническая", "default": "Художественная"}
AGE_BY_KEY = {"kid": "5–7 лет", "default": "8–10 лет"}


def dir_key(title: str) -> str:
    low = title.lower()
    if re.search(r"(волейбол|футбол|самбо)", low):
        return "sport"
    if re.search(r"(информат|3d|моделирован|медиашкол|арифметик|каллиграф|экономик|эрудит|"
                 r"безопасност|издательск|логоритм|инфосфер)", low):
        return "tech"
    return "default"


def age_key(title: str) -> str:
    return "kid" if "малыш" in title.lower() else "default"


def fetch_page(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=40).read().decode("utf-8", errors="replace")


def parse_programs(html: str) -> list[tuple[str, str]]:
    """-> [(название_чистое, url)]. Только раздел «Реализуемые ... программы»."""
    out = []
    i = html.find(MARKER)
    if i < 0:
        return out
    section = html[i:]
    for url, raw_title in re.findall(r'<a href="(http[^"]+\.pdf)"[^>]*>.*?<strong>(.*?)</strong>', section, re.S):
        title = htmlmod.unescape(raw_title).strip()
        # берём текст из кавычек: ... программа "Название"
        parts = title.split('"')
        clean = parts[-2].strip() if len(parts) >= 2 else title
        clean = re.sub(r"\s+", " ", clean).strip().strip("«»\"'“”")
        out.append((clean, url))
    # дедуп по названию+url, сохраняем порядок
    seen = set()
    uniq = []
    for t, u in out:
        k = (t, u)
        if k not in seen:
            seen.add(k)
            uniq.append((t, u))
    return uniq


def slug_persist(title: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9._-]+", "_", title.strip().lower())
    return re.sub(r"_+", "_", s).strip("_") or "prog"


def translit_slug(title: str) -> str:
    TR = {
        "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
        "ж": "zh", "з": "z", "и": "i", "й": "i", "к": "k", "л": "l", "м": "m",
        "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
        "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sch",
        "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    }
    out = []
    for ch in title.strip().lower():
        if ch in TR:
            out.append(TR[ch])
        elif ch.isascii() and ch.isalnum():
            out.append(ch)
        else:
            out.append("_")
    s = "".join(out)
    s = re.sub(r"_+", "_", s).strip("_")
    return s or "prog"


def unique_slugs(titles: list[str]) -> dict[str, str]:
    """Название -> имя файла (без расширения), уникально: повторы получают _2, _3."""
    used: dict[str, int] = {}
    mapping: dict[str, str] = {}
    for t in titles:
        base = translit_slug(t)
        if base in used:
            used[base] += 1
            base = f"{base}_{used[base] + 1}"
        else:
            used[base] = 1
        mapping[t] = base
    return mapping


def get_id(conn: sqlite3.Connection, table: str, column: str, value) -> Optional[int]:
    row = conn.execute(f"SELECT id FROM {table} WHERE {column} = ?", (value,)).fetchone()
    return row[0] if row else None


def ensure_import_user(conn: sqlite3.Connection) -> int:
    uid = get_id(conn, "users", "username", "import")
    if uid:
        return uid
    conn.execute(
        "INSERT INTO users (username, full_name, role, password_hash) VALUES (?, ?, ?, ?)",
        ("import", "Импорт с сайта (сотрудник)", "сотрудник",
         hashlib.sha256("JLpt5ixa".encode()).hexdigest()),
    )
    conn.commit()
    return get_id(conn, "users", "username", "import")


def ensure_direction(conn: sqlite3.Connection, name: str) -> int:
    did = get_id(conn, "directions", "name", name)
    if did:
        return did
    conn.execute("INSERT INTO directions (name, description) VALUES (?, ?)", (name, ""))
    conn.commit()
    return get_id(conn, "directions", "name", name)


def ensure_teacher(conn: sqlite3.Connection, direction_id: int, direction_name: str) -> int:
    label = f"Педагог направления «{direction_name}»"
    tid = get_id(conn, "teachers", "full_name", label)
    if tid:
        return tid
    conn.execute("INSERT INTO teachers (full_name, direction_id) VALUES (?, ?)", (label, direction_id))
    conn.commit()
    return get_id(conn, "teachers", "full_name", label)


def download(url: str, dest: Path) -> bool:
    if dest.exists() and dest.stat().st_size > 2000:
        return True
    try:
        req = urllib.request.Request(url, headers=UA)
        data = urllib.request.urlopen(req, timeout=40).read()
        if len(data) < 2000:
            return False
        dest.write_bytes(data)
        return True
    except Exception as e:
        print(f"    ! не скачался {url}: {e}")
        return False


def main() -> None:
    FILES_DIR.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row

    methodist_id = get_id(conn, "users", "username", "m_sokolova") or 3
    import_id = ensure_import_user(conn)

    # 10 живых ссылок Яндекс.Диска (что реально отдал ucoz + ты залил на диск)
    LIVE_DISK = {
        "Адаптивное самбо": "https://disk.360.yandex.ru/d/LwNiwaTWAH7L2g",
        "Интерьерная игрушка": "https://disk.360.yandex.ru/i/ZFUcK70AsC2vqg",
        "Приглашение к творчеству": "https://disk.360.yandex.ru/d/Meq44hrLEpnavQ",
        "Шерстяные фантазии": "https://disk.360.yandex.ru/i/vEJhOs3eKExvaQ",
        "Текстильная графика": "https://disk.360.yandex.ru/i/nKZFY8RH9NEDXA",
        "Волшебный крючок": "https://disk.360.yandex.ru/i/6ilb0zsIfiLthw",
        "Волшебный мир дерева": "https://disk.360.yandex.ru/i/46KAlVbCv2beBQ",
        "Я - парикмахер": "https://disk.360.yandex.ru/d/fVA3j_DrdHjjIA",
        "Юный Эрудит": "https://disk.360.yandex.ru/i/yon-7dsNbQaoDg",
        "Зажигаем звезды": "https://disk.360.yandex.ru/i/f5vJMKjJUSrykw",
    }
    DEAD_STATUSES = ["на модерации", "на доработке", "черновик"]

    # чистое состояние: в базе только программы с сайта (живые + мёртвые 404)
    conn.execute("DELETE FROM modules")
    conn.execute("DELETE FROM groups")
    conn.execute("DELETE FROM programs")
    conn.commit()

    print("Парсинг страницы:", PAGE_URL)
    try:
        pairs = parse_programs(fetch_page(PAGE_URL))
    except Exception as e:
        print("Не удалось получить страницу:", e)
        pairs = []
    print(f"Найдено программ на странице: {len(pairs)}")

    # имена файлов — транслит названия (уникальные: повторы с суффиксом _2, _3)
    file_names = unique_slugs([t for t, _ in pairs])

    # чистим старые *.pdf (01.pdf и т.п.)
    for old in FILES_DIR.glob("*.pdf"):
        old.unlink()

    manifest = []
    added = not_downloaded = 0
    dead_idx = 0

    for title, url in pairs:
        dkey, akey = dir_key(title), age_key(title)
        direction_name = DIR_BY_KEY[dkey]
        age = AGE_BY_KEY[akey]
        did = ensure_direction(conn, direction_name)
        tid = ensure_teacher(conn, did, direction_name)
        aid = get_id(conn, "age_groups", "label", age) or 2
        fname = file_names[title] + ".pdf"
        fpath = FILES_DIR / fname
        ok = download(url, fpath)

        if ok:
            # живой файл: «принята» + ссылка на Диск (если уже залита)
            status = "принята"
            disk_link = LIVE_DISK.get(title, "")
        else:
            # на сайте есть, ucoz 404: файла нет, раскидываем по рабочим статусам
            not_downloaded += 1
            status = DEAD_STATUSES[dead_idx % len(DEAD_STATUSES)]
            dead_idx += 1
            disk_link = ""

        conn.execute(
            """INSERT INTO programs
                   (title, direction_id, age_group_id, teacher_id, hours_per_week,
                    study_years, annotation, disk_link, status, submitted_by,
                    submitted_at, reviewed_by, reviewed_at)
               VALUES (?, ?, ?, ?, 2, 1, ?, ?, ?, ?, date('now'), ?, date('now'))""",
            (title, did, aid, tid, f"Импорт с сайта РЦДО: {title}", disk_link, status,
             import_id, methodist_id),
        )
        conn.commit()
        added += 1
        note = f"{fname} (скачался)" if ok else f"{fname} — 404, статус «{status}»"
        manifest.append((title, url, note))
        print(f"[{added}] {title} -> {fname}  [{status}]" + ("" if ok else "  (404)"))

    # манифест «программа -> локальный файл» для загрузки на Яндекс.Диск


if __name__ == "__main__":
    main()