-- Список сохранённых персонажей с расой и классом
SELECT c.id, c.name, r.name AS race, k.name AS class, c.level, c.hp
FROM characters c JOIN races r ON r.id=c.race_id JOIN classes k ON k.id=c.class_id
ORDER BY c.id;
-- Количество сохранённых персонажей каждого класса (в том числе нулевое)
SELECT k.name, COUNT(c.id) AS total FROM classes k
LEFT JOIN characters c ON c.class_id=k.id GROUP BY k.id, k.name ORDER BY k.id;
-- Снаряжение персонажей (идентификатор различает одноимённых героев)
SELECT c.id AS character_id, c.name, i.name AS item
FROM inventory v JOIN characters c ON c.id=v.character_id JOIN items i ON i.id=v.item_id
ORDER BY c.id, v.rowid;
-- Проверка ссылочной целостности (ожидается пустой результат)
PRAGMA foreign_key_check;
-- Проверка целостности и версии схемы
PRAGMA integrity_check;
PRAGMA user_version;
