"""Модуль логики: данные игры и генерация персонажа (в духе Pathfinder)."""
import json
import random
from dataclasses import dataclass, field, asdict

STATS = ["Сила", "Ловкость", "Телосложение", "Интеллект", "Мудрость", "Харизма"]

RACES = {
    "Человек":  {"bonus": {"Сила": 1, "Харизма": 1}, "speed": 30,
                 "names": (["Ален", "Бор", "Кай", "Мар", "Тор"], ["дер", "мир", "ран", "вин", "лас"])},
    "Эльф":     {"bonus": {"Ловкость": 2, "Интеллект": 1}, "speed": 30,
                 "names": (["Ли", "Эла", "Фа", "Сил", "Ири"], ["ориэль", "андил", "эния", "ведрин", "лориэн"])},
    "Дварф":    {"bonus": {"Телосложение": 2, "Мудрость": 1}, "speed": 20,
                 "names": (["Бал", "Дрог", "Торг", "Гимли", "Кор"], ["ин", "ар", "грим", "бур", "дан"])},
    "Полурослик": {"bonus": {"Ловкость": 2, "Харизма": 1}, "speed": 20,
                 "names": (["Пип", "Мер", "Роз", "Сэм", "Бил"], ["ли", "бо", "вис", "то", "ни"])},
    "Орк":      {"bonus": {"Сила": 2, "Телосложение": 1}, "speed": 30,
                 "names": (["Грош", "Ур", "Мог", "Шаг", "Ург"], ["нак", "дош", "рук", "баш", "зог"])},
}

CLASSES = {
    "Воин":    {"die": 10, "priority": ["Сила", "Телосложение", "Ловкость", "Мудрость", "Харизма", "Интеллект"],
                "gear": ["Длинный меч", "Кольчуга", "Щит", "Арбалет"]},
    "Маг":     {"die": 6, "priority": ["Интеллект", "Ловкость", "Телосложение", "Мудрость", "Харизма", "Сила"],
                "gear": ["Боевой посох", "Книга заклинаний", "Мешочек с компонентами"]},
    "Плут":    {"die": 8, "priority": ["Ловкость", "Интеллект", "Харизма", "Телосложение", "Мудрость", "Сила"],
                "gear": ["Короткий меч", "Кинжалы (3 шт.)", "Воровские инструменты", "Кожаный доспех"]},
    "Жрец":    {"die": 8, "priority": ["Мудрость", "Телосложение", "Харизма", "Сила", "Ловкость", "Интеллект"],
                "gear": ["Булава", "Священный символ", "Кольчужная рубаха"]},
    "Следопыт": {"die": 10, "priority": ["Ловкость", "Мудрость", "Телосложение", "Сила", "Интеллект", "Харизма"],
                "gear": ["Длинный лук", "Колчан со стрелами", "Охотничий нож", "Кожаный доспех"]},
    "Бард":    {"die": 8, "priority": ["Харизма", "Ловкость", "Телосложение", "Интеллект", "Мудрость", "Сила"],
                "gear": ["Рапира", "Лютня", "Костюм артиста"]},
}

ALIGNMENTS = ["Законно-добрый", "Нейтрально-добрый", "Хаотично-добрый", "Законно-нейтральный",
              "Истинно нейтральный", "Хаотично-нейтральный", "Законно-злой", "Нейтрально-злой", "Хаотично-злой"]
BACKGROUNDS = ["Бывший солдат", "Беглый ученик мага", "Потомок разорённого рода", "Странствующий торговец",
               "Сирота из портового города", "Отшельник из горного монастыря", "Охотник из пограничного леса"]


def modifier(score: int) -> int:
    """Модификатор характеристики: (значение - 10) // 2."""
    return (score - 10) // 2


def roll_4d6_drop_lowest(rng: random.Random) -> int:
    dice = sorted(rng.randint(1, 6) for _ in range(4))
    return sum(dice[1:])


@dataclass
class Character:
    name: str
    race: str
    char_class: str
    level: int
    alignment: str
    background: str
    stats: dict
    hp: int
    speed: int
    gear: list = field(default_factory=list)

    def to_text(self) -> str:
        lines = [f"{self.name} — {self.race}, {self.char_class} {self.level}-го уровня",
                 f"Мировоззрение: {self.alignment}", f"Предыстория: {self.background}",
                 f"Здоровье: {self.hp}   Скорость: {self.speed} фт."]
        for stat in STATS:
            v = self.stats[stat]
            lines.append(f"  {stat:<13}{v:>3} ({modifier(v):+d})")
        lines.append("Снаряжение: " + ", ".join(self.gear))
        return "\n".join(lines)

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)


def make_name(race: str, rng: random.Random) -> str:
    start, end = RACES[race]["names"]
    return rng.choice(start) + rng.choice(end)


def generate(race=None, char_class=None, level=1, rng=None) -> Character:
    """Создаёт случайного персонажа; незаданные параметры выбираются случайно."""
    rng = rng or random.Random()
    if race is not None and race not in RACES:
        raise ValueError(f"Неизвестная раса: {race}")
    if char_class is not None and char_class not in CLASSES:
        raise ValueError(f"Неизвестный класс: {char_class}")
    if type(level) is not int or not 1 <= level <= 20:
        raise ValueError("Уровень должен быть от 1 до 20")
    race = race or rng.choice(list(RACES))
    char_class = char_class or rng.choice(list(CLASSES))
    info = CLASSES[char_class]

    rolls = sorted((roll_4d6_drop_lowest(rng) for _ in STATS), reverse=True)
    stats = dict(zip(info["priority"], rolls))          # лучшие значения - в главные характеристики
    for stat, bonus in RACES[race]["bonus"].items():
        stats[stat] += bonus

    con = modifier(stats["Телосложение"])
    hp = max(1, info["die"] + con)
    for _ in range(level - 1):
        hp += max(1, rng.randint(1, info["die"]) + con)

    return Character(make_name(race, rng), race, char_class, level, rng.choice(ALIGNMENTS),
                     rng.choice(BACKGROUNDS), stats, hp, RACES[race]["speed"], list(info["gear"]))
