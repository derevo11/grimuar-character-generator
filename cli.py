"""Консольный интерфейс генератора персонажей."""
import argparse
import random
import sqlite3
import sys
from database import Database, default_database_path
from export_file import write_export

from character import RACES, CLASSES, generate


def main():
    p = argparse.ArgumentParser(description="Генератор персонажей для фэнтезийной RPG")
    p.add_argument("--race", choices=list(RACES), help="раса (по умолчанию случайная)")
    p.add_argument("--cls", choices=list(CLASSES), help="класс (по умолчанию случайный)")
    p.add_argument("--level", type=int, default=1, help="уровень, 1-20")
    p.add_argument("--count", type=int, default=1, help="сколько персонажей создать")
    p.add_argument("--seed", type=int, help="зерно генератора для повторяемости")
    p.add_argument("--json", action="store_true", help="вывести в формате JSON")
    p.add_argument("--save", metavar="ФАЙЛ", help="сохранить результат в файл")
    p.add_argument("--store", action="store_true", help="сохранить в базу данных")
    args = p.parse_args()
    if not 1 <= args.count <= 1000:
        p.error("Количество должно быть от 1 до 1000")

    rng = random.Random(args.seed)
    try:
        chars = [generate(args.race, args.cls, args.level, rng) for _ in range(args.count)]
    except ValueError as err:
        p.error(str(err))
    sep = ",\n" if args.json else "\n\n"
    text = sep.join(c.to_json() if args.json else c.to_text() for c in chars)
    if args.json and args.count > 1:
        text = "[\n" + text + "\n]"
    print(text)
    if args.save:
        try:
            write_export(args.save, text + "\n", default_database_path())
        except (OSError, ValueError) as err:
            p.error(f"Ошибка экспорта: {err}")
        print(f"Сохранено в {args.save}", file=sys.stderr)
    if args.store:
        try:
            db = Database()
            db.save_many(chars)
        except (sqlite3.Error, OSError, ValueError) as err:
            p.error(f"Ошибка базы данных: {err}")
        print("Персонажи сохранены в БД", file=sys.stderr)


if __name__ == "__main__":
    main()
