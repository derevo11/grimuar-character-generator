"""Хранение персонажей в SQLite."""
import os
import sqlite3
import sys
import tempfile
from contextlib import closing, contextmanager
from pathlib import Path

from character import Character, RACES, CLASSES, STATS


SCHEMA_VERSION = 1
STAT_COLUMNS = ('strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma')
TABLE_COLUMNS = {
    'races': 'id, name, speed',
    'classes': 'id, name, hit_die',
    'characters': 'id, name, race_id, class_id, level, alignment, background, hp, created_at',
    'stats': 'character_id, ' + ', '.join(STAT_COLUMNS),
    'items': 'id, name',
    'inventory': 'character_id, item_id',
}


def default_database_path():
    if getattr(sys, 'frozen', False):
        return Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'Grimuar' / 'characters.db'
    return Path(__file__).with_name('characters.db')


class Database:
    def __init__(self, path=None):
        self.path = Path(path if path is not None else default_database_path()).resolve()
        if path is None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            # Блокируем запись до определения версии, чтобы два запуска не начали миграцию одновременно.
            conn.execute('BEGIN IMMEDIATE')
            version = conn.execute('PRAGMA user_version').fetchone()[0]
            if version == 0:
                tables = {row[0] for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                )}
                if tables:
                    if tables != set(TABLE_COLUMNS):
                        raise sqlite3.DatabaseError('Неизвестная структура базы данных. Обновление отменено.')
                    backup = self._backup()
                    try:
                        self._migrate(conn)
                        self._sync_catalogs(conn)
                        self._check_integrity(conn)
                    except (sqlite3.Error, OSError) as err:
                        raise sqlite3.DatabaseError(
                            f'Миграция отменена. Резервная копия: {backup}. Причина: {err}'
                        ) from err
                else:
                    self._create_schema(conn)
                    self._sync_catalogs(conn)
            elif version == SCHEMA_VERSION:
                self._sync_catalogs(conn)
            else:
                raise sqlite3.DatabaseError(f'Неподдерживаемая версия схемы БД: {version}.')

    def _backup(self):
        # Отдельное читающее соединение видит состояние до миграции, включая данные WAL.
        with tempfile.NamedTemporaryFile(prefix=self.path.name + '.v0-', suffix='.bak',
                                         dir=self.path.parent, delete=False) as file:
            backup = Path(file.name)
        with closing(sqlite3.connect(self.path.as_uri() + '?mode=ro', uri=True)) as source:
            with closing(sqlite3.connect(backup)) as destination:
                source.backup(destination)
                self._check_integrity(destination, check_foreign_keys=False)
        return backup

    @staticmethod
    def _create_schema(conn):
        # executescript завершает ранее начатую транзакцию. Выполняем DDL по операторам.
        schema = Path(__file__).with_name('schema.sql').read_text(encoding='utf-8')
        statement = ''
        for line in schema.splitlines(keepends=True):
            statement += line
            if sqlite3.complete_statement(statement):
                conn.execute(statement)
                statement = ''

    @classmethod
    def _migrate(cls, conn):
        # Не отбрасываем пользовательские столбцы, индексы, представления или триггеры неизвестной схемы.
        for table, columns in TABLE_COLUMNS.items():
            actual = {row['name'] for row in conn.execute(f'PRAGMA table_info({table})')}
            if actual != set(columns.split(', ')):
                raise sqlite3.DatabaseError(f'Неизвестный состав столбцов таблицы {table}.')
        if conn.execute("SELECT 1 FROM sqlite_master WHERE type IN ('view', 'trigger', 'index') AND sql IS NOT NULL").fetchone():
            raise sqlite3.DatabaseError('Обнаружены дополнительные объекты схемы. Требуется ручная миграция.')
        if conn.execute('SELECT 1 FROM inventory WHERE character_id IS NULL OR item_id IS NULL').fetchone():
            raise sqlite3.IntegrityError('В старой базе есть пустые ключи инвентаря. Требуется исправление данных.')
        # Сначала переносим все таблицы, затем копируем записи с прежними идентификаторами.
        for table in TABLE_COLUMNS:
            conn.execute(f'ALTER TABLE {table} RENAME TO {table}_old')
        cls._create_schema(conn)
        for table, columns in TABLE_COLUMNS.items():
            conn.execute(f'INSERT INTO {table} ({columns}) SELECT {columns} FROM {table}_old ORDER BY rowid')
        for table in reversed(TABLE_COLUMNS):
            conn.execute(f'DROP TABLE {table}_old')

    @staticmethod
    def _check_integrity(conn, check_foreign_keys=True):
        if [row[0] for row in conn.execute('PRAGMA integrity_check')] != ['ok']:
            raise sqlite3.DatabaseError('Проверка целостности БД завершилась ошибкой.')
        if check_foreign_keys and conn.execute('PRAGMA foreign_key_check').fetchone():
            raise sqlite3.IntegrityError('Обнаружены нарушения внешних ключей.')

    @staticmethod
    def _sync_catalogs(conn):
        # Сохраняем идентификаторы и пользовательские позиции, актуализируем известные правила.
        conn.executemany('''INSERT INTO races(name, speed) VALUES (?, ?)
            ON CONFLICT(name) DO UPDATE SET speed=excluded.speed WHERE speed<>excluded.speed''',
            [(name, value['speed']) for name, value in RACES.items()])
        conn.executemany('''INSERT INTO classes(name, hit_die) VALUES (?, ?)
            ON CONFLICT(name) DO UPDATE SET hit_die=excluded.hit_die WHERE hit_die<>excluded.hit_die''',
            [(name, value['die']) for name, value in CLASSES.items()])
        conn.executemany('INSERT OR IGNORE INTO items(name) VALUES (?)',
            [(name,) for name in sorted({item for cls in CLASSES.values() for item in cls['gear']})])

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.row_factory = sqlite3.Row
            conn.execute('PRAGMA foreign_keys=ON')
            with conn:
                yield conn

    @staticmethod
    def _save(conn, hero):
        race = conn.execute('SELECT id FROM races WHERE name=?', (hero.race,)).fetchone()
        cls = conn.execute('SELECT id FROM classes WHERE name=?', (hero.char_class,)).fetchone()
        if race is None or cls is None:
            raise ValueError('Неизвестная раса или класс персонажа.')
        if not hero.name.strip():
            raise ValueError('Имя персонажа не может быть пустым.')
        values = [hero.level, hero.hp, *(hero.stats[s] for s in STATS)]
        if any(type(value) is not int for value in values):
            raise ValueError('Уровень, здоровье и характеристики должны быть целыми числами.')
        cur = conn.execute('''INSERT INTO characters(name, race_id, class_id, level, alignment, background, hp)
            VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (hero.name, race[0], cls[0], hero.level, hero.alignment, hero.background, hero.hp))
        hid = cur.lastrowid
        conn.execute(f'INSERT INTO stats(character_id, {", ".join(STAT_COLUMNS)}) VALUES (?, ?, ?, ?, ?, ?, ?)',
                     (hid, *(hero.stats[s] for s in STATS)))
        for item in dict.fromkeys(hero.gear):
            conn.execute('INSERT OR IGNORE INTO items(name) VALUES (?)', (item,))
            conn.execute('INSERT INTO inventory(character_id, item_id) SELECT ?, id FROM items WHERE name=?',
                         (hid, item))
        return hid

    def save(self, hero):
        with self.connect() as conn:
            return self._save(conn, hero)

    def save_many(self, heroes):
        """Сохраняет весь пакет CLI в одной транзакции."""
        with self.connect() as conn:
            return [self._save(conn, hero) for hero in heroes]

    def list(self):
        with self.connect() as conn:
            return conn.execute('''SELECT c.id, c.name, r.name AS race, k.name AS class, c.level, c.created_at
                FROM characters c JOIN races r ON r.id=c.race_id JOIN classes k ON k.id=c.class_id
                ORDER BY c.id DESC''').fetchall()

    def get(self, hid):
        with self.connect() as conn:
            conn.execute('BEGIN')
            row = conn.execute('''SELECT c.name, c.level, c.alignment, c.background, c.hp,
                r.name AS race, r.speed, k.name AS class FROM characters c
                JOIN races r ON r.id=c.race_id JOIN classes k ON k.id=c.class_id WHERE c.id=?''', (hid,)).fetchone()
            if row is None:
                raise ValueError('Персонаж не найден.')
            stats = conn.execute(f'SELECT {", ".join(STAT_COLUMNS)} FROM stats WHERE character_id=?', (hid,)).fetchone()
            if stats is None:
                raise ValueError(f'У персонажа № {hid} отсутствуют характеристики. Проверьте архив.')
            gear = [r[0] for r in conn.execute('''SELECT i.name FROM inventory v JOIN items i ON i.id=v.item_id
                WHERE v.character_id=? ORDER BY v.rowid''', (hid,))]
            return Character(row['name'], row['race'], row['class'], row['level'], row['alignment'],
                             row['background'], dict(zip(STATS, stats)), row['hp'], row['speed'], gear)

    def delete(self, hid):
        with self.connect() as conn:
            return conn.execute('DELETE FROM characters WHERE id=?', (hid,)).rowcount > 0
