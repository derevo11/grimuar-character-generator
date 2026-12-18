import io
import os
import unittest, tempfile, random, json, sqlite3, subprocess, sys
from contextlib import closing, redirect_stderr, redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from character import generate, RACES, CLASSES, STATS
from database import Database, SCHEMA_VERSION, STAT_COLUMNS
from export_file import write_export


# Исходная схема редакций 2.0 и 2.1 до введения user_version.
LEGACY_SCHEMA = '''
CREATE TABLE races(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, speed INTEGER NOT NULL CHECK(speed>0));
CREATE TABLE classes(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, hit_die INTEGER NOT NULL CHECK(hit_die>0));
CREATE TABLE characters(id INTEGER PRIMARY KEY, name TEXT NOT NULL, race_id INTEGER NOT NULL REFERENCES races(id), class_id INTEGER NOT NULL REFERENCES classes(id), level INTEGER NOT NULL CHECK(level BETWEEN 1 AND 20), alignment TEXT NOT NULL, background TEXT NOT NULL, hp INTEGER NOT NULL CHECK(hp>0), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE stats(character_id INTEGER PRIMARY KEY REFERENCES characters(id) ON DELETE CASCADE, strength INTEGER NOT NULL CHECK(strength BETWEEN 3 AND 20), dexterity INTEGER NOT NULL CHECK(dexterity BETWEEN 3 AND 20), constitution INTEGER NOT NULL CHECK(constitution BETWEEN 3 AND 20), intelligence INTEGER NOT NULL CHECK(intelligence BETWEEN 3 AND 20), wisdom INTEGER NOT NULL CHECK(wisdom BETWEEN 3 AND 20), charisma INTEGER NOT NULL CHECK(charisma BETWEEN 3 AND 20));
CREATE TABLE items(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
CREATE TABLE inventory(character_id INTEGER REFERENCES characters(id) ON DELETE CASCADE, item_id INTEGER REFERENCES items(id), PRIMARY KEY(character_id,item_id));
'''


def make_legacy(path, nullable=True, bad_key=False, bad_level=False):
    schema = LEGACY_SCHEMA
    if not nullable:
        schema = schema.replace('inventory(character_id INTEGER REFERENCES', 'inventory(character_id INTEGER NOT NULL REFERENCES').replace('CASCADE, item_id INTEGER REFERENCES', 'CASCADE, item_id INTEGER NOT NULL REFERENCES')
    hero = generate('Человек', 'Воин', rng=random.Random(42))
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.executescript(schema)
        conn.execute('INSERT INTO races VALUES (7, ?, ?)', (hero.race, hero.speed))
        conn.execute('INSERT INTO classes VALUES (9, ?, ?)', (hero.char_class, CLASSES[hero.char_class]['die']))
        conn.execute('INSERT INTO characters VALUES (42, ?, 7, 9, ?, ?, ?, ?, ?)',
                     (hero.name, 1.5 if bad_level else hero.level, hero.alignment, hero.background, hero.hp, '2026-01-01 10:00:00'))
        conn.execute('INSERT INTO stats VALUES (?, ?, ?, ?, ?, ?, ?)', (42, *(hero.stats[s] for s in STATS)))
        for item_id, item in enumerate(hero.gear, 20):
            conn.execute('INSERT INTO items VALUES (?, ?)', (item_id, item))
            conn.execute('INSERT INTO inventory VALUES (?, ?)', (None if bad_key else 42, item_id))
    return hero

class Tests(unittest.TestCase):
    def test_combinations(self):
        for race in RACES:
            for cls in CLASSES:
                for level in range(1,21):
                    h=generate(race,cls,level,random.Random(42))
                    self.assertEqual((h.race,h.char_class,h.level),(race,cls,level))
                    self.assertEqual(set(h.stats),set(STATS)); self.assertTrue(all(3<=v<=20 for v in h.stats.values()));self.assertGreaterEqual(h.hp,level)
    def test_seed(self):
        self.assertEqual(generate(rng=random.Random(7)),generate(rng=random.Random(7)))
    def test_invalid(self):
        for params in ({'level':0},{'level':21},{'level':1.5},{'race':'?'},{'char_class':'?'}):
            with self.assertRaises(ValueError):generate(**params)
    def test_database(self):
        with tempfile.TemporaryDirectory() as d:
            db=Database(Path(d)/'test.db'); h=generate(rng=random.Random(7));hid=db.save(h)
            self.assertEqual(db.get(hid),h);self.assertEqual(len(db.list()),1)
            self.assertTrue(db.delete(hid));self.assertEqual(db.list(),[])
            with db.connect() as c:
                self.assertEqual(c.execute('SELECT COUNT(*) FROM stats').fetchone()[0],0);self.assertEqual(c.execute('SELECT COUNT(*) FROM inventory').fetchone()[0],0);self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
    def test_inventory_constraints(self):
        with tempfile.TemporaryDirectory() as d:
            db=Database(Path(d)/'test.db'); hid=db.save(generate())
            for values in ((None,1),(hid,None),(hid,-1)):
                with self.assertRaises(sqlite3.IntegrityError):
                    with db.connect() as c: c.execute('INSERT INTO inventory VALUES (?,?)',values)

    def test_migration(self):
        with tempfile.TemporaryDirectory() as d:
            for nullable in (True, False):
                with self.subTest(nullable=nullable):
                    path = Path(d) / f'old-{nullable}.db'
                    hero = make_legacy(path, nullable)
                    db = Database(path)
                    self.assertEqual(db.get(42), hero)
                    with db.connect() as c:
                        self.assertEqual(c.execute('PRAGMA user_version').fetchone()[0], SCHEMA_VERSION)
                        self.assertEqual(c.execute('SELECT created_at FROM characters').fetchone()[0], '2026-01-01 10:00:00')
                        self.assertEqual(c.execute('SELECT race_id, class_id FROM characters').fetchone()[:], (7, 9))
                        self.assertTrue(all(r['notnull'] for r in c.execute('PRAGMA table_info(inventory)')))
                        self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(), [])
                    backup, = Path(d).glob(path.name + '.v0-*.bak')
                    with closing(sqlite3.connect(backup)) as c:
                        self.assertEqual(c.execute('PRAGMA user_version').fetchone()[0], 0)
                        self.assertEqual(c.execute('SELECT name FROM characters WHERE id=42').fetchone()[0], hero.name)
                    self.assertEqual(Database(path).get(42), hero)
                    self.assertEqual(len(list(Path(d).glob(path.name + '.v0-*.bak'))), 1)

    def test_migration_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            for bad_key in (True, False):
                path = Path(d) / f'invalid-{bad_key}.db'
                make_legacy(path, bad_key=bad_key, bad_level=not bad_key)
                before = path.read_bytes()
                with self.assertRaisesRegex(sqlite3.DatabaseError, 'Резервная копия'):
                    Database(path)
                self.assertEqual(path.read_bytes(), before)
                with closing(sqlite3.connect(path)) as c:
                    self.assertEqual(c.execute('PRAGMA user_version').fetchone()[0], 0)
                    self.assertEqual(c.execute('SELECT count(*) FROM characters').fetchone()[0], 1)
                self.assertEqual(len(list(Path(d).glob(path.name + '.v0-*.bak'))), 1)

    def test_schema_constraints_and_missing_stats(self):
        with tempfile.TemporaryDirectory() as d:
            db = Database(Path(d) / 'test.db')
            hid = db.save(generate())
            fields = [('characters', 'level'), ('characters', 'hp'), ('races', 'speed'), ('classes', 'hit_die')]
            fields += [('stats', name) for name in STAT_COLUMNS]
            for table, field in fields:
                for value in (5.5, 'abc', None):
                    with self.subTest(table=table, field=field, value=value):
                        with self.assertRaises(sqlite3.IntegrityError), db.connect() as c:
                            c.execute(f'UPDATE {table} SET {field}=?', (value,))
            for name in ('', ' ', '\t\n', '\u00a0'):
                with self.assertRaises(sqlite3.IntegrityError), db.connect() as c:
                    c.execute('UPDATE characters SET name=?', (name,))
            with db.connect() as c:
                c.execute('DELETE FROM stats WHERE character_id=?', (hid,))
            with self.assertRaisesRegex(ValueError, 'отсутствуют характеристики'):
                db.get(hid)

    def test_catalog_sync_and_atomic_save(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'test.db'
            db = Database(path)
            hero = generate('Человек', 'Воин')
            hid = db.save(hero)
            with db.connect() as c:
                c.execute('UPDATE races SET speed=99 WHERE name=?', (hero.race,))
                c.execute('UPDATE classes SET hit_die=99 WHERE name=?', (hero.char_class,))
                c.execute('INSERT INTO items(name) VALUES (?)', ('Особый предмет',))
            db = Database(path)
            self.assertEqual(db.get(hid), hero)
            with db.connect() as c:
                self.assertEqual(c.execute('SELECT hit_die FROM classes WHERE name=?', (hero.char_class,)).fetchone()[0], 10)
                self.assertIsNotNone(c.execute('SELECT id FROM items WHERE name=?', ('Особый предмет',)).fetchone())
            bad = replace(hero, stats={**hero.stats, STATS[0]: 99})
            with self.assertRaises(sqlite3.IntegrityError):
                db.save_many([hero, bad])
            self.assertEqual(len(db.list()), 1)
            self.assertEqual(db.get(hid), hero)

    def test_export_protects_databases(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'test.db'
            db = Database(path)
            db.save(generate())
            before = path.read_bytes()
            alias = Path(d) / 'alias.json'
            os.link(path, alias)
            targets = [path, Path(os.path.relpath(path)), alias]
            if os.name == 'nt':
                targets.append(path.with_name(path.name.upper()))
            for target in targets:
                with self.subTest(target=target), self.assertRaisesRegex(ValueError, 'баз'):
                    write_export(target, '{}', path)
            other = Path(d) / 'backup.json'
            with closing(sqlite3.connect(other)) as c, c:
                c.execute('CREATE TABLE data(id INTEGER)')
            with self.assertRaises(ValueError):
                write_export(other, '{}', path)
            self.assertEqual(path.read_bytes(), before)
            # Защита пути будущей БД срабатывает до её создания.
            future = Path(d) / 'future.db'
            with self.assertRaises(ValueError):
                write_export(future, '{}', future)
            self.assertFalse(future.exists())

    def test_export_atomic_failure(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'hero.json'
            path.write_text('старое содержимое', encoding='utf-8')
            with patch('export_file.os.replace', side_effect=PermissionError('Ошибка записи')):
                with self.assertRaises(PermissionError):
                    write_export(path, '{}', Path(d) / 'database.db')
            self.assertEqual(path.read_text(encoding='utf-8'), 'старое содержимое')
            self.assertEqual(list(Path(d).glob('.grimuar-*.tmp')), [])
            write_export(path, '{"ok": true}', Path(d) / 'database.db')
            self.assertEqual(json.loads(path.read_text(encoding='utf-8')), {'ok': True})

    def test_cli_export_and_db_errors(self):
        import cli
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'characters.db'
            Database(path)
            before = path.read_bytes()
            with patch('cli.default_database_path', return_value=path), patch('sys.argv', ['cli.py', '--json', '--save', str(path)]), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as errors:
                with self.assertRaises(SystemExit) as exc:
                    cli.main()
                self.assertEqual(exc.exception.code, 2)
                self.assertIn('Ошибка экспорта', errors.getvalue())
            self.assertEqual(path.read_bytes(), before)
            with patch('cli.Database', side_effect=sqlite3.DatabaseError('Тест')), patch('sys.argv', ['cli.py', '--store']), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as errors:
                with self.assertRaises(SystemExit):
                    cli.main()
                self.assertIn('Ошибка базы данных', errors.getvalue())

    def test_gui_details_and_export(self):
        import tkinter as tk
        from gui import App
        with tempfile.TemporaryDirectory() as d:
            db = Database(Path(d) / 'test.db')
            try:
                app = App(db)
            except tk.TclError as err:
                self.skipTest(f'Графическое окружение недоступно: {err}')
            try:
                app.geometry('1050x760')
                hero = generate('Дварф', 'Воин', rng=random.Random(42))
                app.show(hero)
                app.update()
                self.assertIn(hero.gear[-1], app.details.get('1.0', 'end'))
                app.details.see('end-1c')
                app.update()
                self.assertEqual(app.details.yview()[1], 1.0)
                self.assertIsNotNone(app.details.dlineinfo('end-1c'))
                self.assertTrue(app.bind('<F1>'))
                with patch('gui.messagebox.showinfo') as info:
                    app.show_help()
                    self.assertIn(str(db.path), info.call_args.args[1])
                app.on_save()
                before = db.path.read_bytes()
                with patch('gui.filedialog.asksaveasfilename', return_value=str(db.path)), patch('gui.messagebox.showerror') as error:
                    app.export()
                    self.assertIn('баз', error.call_args.args[1])
                self.assertEqual(db.path.read_bytes(), before)
                destination = Path(d) / 'hero.json'
                with patch('gui.filedialog.asksaveasfilename', return_value=str(destination)):
                    app.export()
                self.assertEqual(json.loads(destination.read_text(encoding='utf-8')), json.loads(hero.to_json()))
            finally:
                app.destroy()

    def test_cli_json(self):
        out=subprocess.check_output([sys.executable,'cli.py','--json','--count','2','--seed','7'],text=True);self.assertEqual(len(json.loads(out)),2)
    def test_cli_count(self):
        p=subprocess.run([sys.executable,'cli.py','--count','0'],capture_output=True);self.assertNotEqual(p.returncode,0)

if __name__=='__main__':unittest.main()
