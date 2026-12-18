"""Безопасное сохранение экспортируемого текста и JSON."""
import os
import tempfile
from pathlib import Path


def _check_destination(target, database_path):
    database = Path(database_path).resolve()
    protected = [database, *(Path(str(database) + suffix) for suffix in ('-wal', '-shm', '-journal'))]
    for path in protected:
        if os.path.normcase(str(target)) == os.path.normcase(str(path.resolve())):
            raise ValueError('Нельзя экспортировать данные в файл базы данных SQLite или её служебный файл.')
        try:
            if target.samefile(path):
                raise ValueError('Нельзя экспортировать данные в файл базы данных SQLite или её служебный файл.')
        except FileNotFoundError:
            pass
    # Защищаем также другие существующие базы, включая резервные копии.
    try:
        with target.open('rb') as file:
            if file.read(16) == b'SQLite format 3\x00':
                raise ValueError('Нельзя перезаписывать существующую базу данных SQLite.')
    except FileNotFoundError:
        pass


def write_export(path, text, database_path):
    target = Path(path).resolve()
    _check_destination(target, database_path)
    temporary = None
    try:
        # Записываем в том же каталоге, чтобы заменить готовый файл атомарно.
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=target.parent,
                                         prefix='.grimuar-', suffix='.tmp', delete=False) as file:
            temporary = Path(file.name)
            file.write(text)
            file.flush()
            os.fsync(file.fileno())
        _check_destination(target, database_path)
        os.replace(temporary, target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
