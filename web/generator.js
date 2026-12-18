"use strict";

(() => {
    // Игровые правила перенесены из character.py.
    const STATS = [
      "Сила",
      "Ловкость",
      "Телосложение",
      "Интеллект",
      "Мудрость",
      "Харизма"
    ];

    const RACES = {
      "Человек": {
        "bonus": {
          "Сила": 1,
          "Харизма": 1
        },
        "speed": 30,
        "names": [
          [
            "Ален",
            "Бор",
            "Кай",
            "Мар",
            "Тор"
          ],
          [
            "дер",
            "мир",
            "ран",
            "вин",
            "лас"
          ]
        ]
      },
      "Эльф": {
        "bonus": {
          "Ловкость": 2,
          "Интеллект": 1
        },
        "speed": 30,
        "names": [
          [
            "Ли",
            "Эла",
            "Фа",
            "Сил",
            "Ири"
          ],
          [
            "ориэль",
            "андил",
            "эния",
            "ведрин",
            "лориэн"
          ]
        ]
      },
      "Дварф": {
        "bonus": {
          "Телосложение": 2,
          "Мудрость": 1
        },
        "speed": 20,
        "names": [
          [
            "Бал",
            "Дрог",
            "Торг",
            "Гимли",
            "Кор"
          ],
          [
            "ин",
            "ар",
            "грим",
            "бур",
            "дан"
          ]
        ]
      },
      "Полурослик": {
        "bonus": {
          "Ловкость": 2,
          "Харизма": 1
        },
        "speed": 20,
        "names": [
          [
            "Пип",
            "Мер",
            "Роз",
            "Сэм",
            "Бил"
          ],
          [
            "ли",
            "бо",
            "вис",
            "то",
            "ни"
          ]
        ]
      },
      "Орк": {
        "bonus": {
          "Сила": 2,
          "Телосложение": 1
        },
        "speed": 30,
        "names": [
          [
            "Грош",
            "Ур",
            "Мог",
            "Шаг",
            "Ург"
          ],
          [
            "нак",
            "дош",
            "рук",
            "баш",
            "зог"
          ]
        ]
      }
    };

    const CLASSES = {
      "Воин": {
        "die": 10,
        "priority": [
          "Сила",
          "Телосложение",
          "Ловкость",
          "Мудрость",
          "Харизма",
          "Интеллект"
        ],
        "gear": [
          "Длинный меч",
          "Кольчуга",
          "Щит",
          "Арбалет"
        ]
      },
      "Маг": {
        "die": 6,
        "priority": [
          "Интеллект",
          "Ловкость",
          "Телосложение",
          "Мудрость",
          "Харизма",
          "Сила"
        ],
        "gear": [
          "Боевой посох",
          "Книга заклинаний",
          "Мешочек с компонентами"
        ]
      },
      "Плут": {
        "die": 8,
        "priority": [
          "Ловкость",
          "Интеллект",
          "Харизма",
          "Телосложение",
          "Мудрость",
          "Сила"
        ],
        "gear": [
          "Короткий меч",
          "Кинжалы (3 шт.)",
          "Воровские инструменты",
          "Кожаный доспех"
        ]
      },
      "Жрец": {
        "die": 8,
        "priority": [
          "Мудрость",
          "Телосложение",
          "Харизма",
          "Сила",
          "Ловкость",
          "Интеллект"
        ],
        "gear": [
          "Булава",
          "Священный символ",
          "Кольчужная рубаха"
        ]
      },
      "Следопыт": {
        "die": 10,
        "priority": [
          "Ловкость",
          "Мудрость",
          "Телосложение",
          "Сила",
          "Интеллект",
          "Харизма"
        ],
        "gear": [
          "Длинный лук",
          "Колчан со стрелами",
          "Охотничий нож",
          "Кожаный доспех"
        ]
      },
      "Бард": {
        "die": 8,
        "priority": [
          "Харизма",
          "Ловкость",
          "Телосложение",
          "Интеллект",
          "Мудрость",
          "Сила"
        ],
        "gear": [
          "Рапира",
          "Лютня",
          "Костюм артиста"
        ]
      }
    };

    const ALIGNMENTS = [
      "Законно-добрый",
      "Нейтрально-добрый",
      "Хаотично-добрый",
      "Законно-нейтральный",
      "Истинно нейтральный",
      "Хаотично-нейтральный",
      "Законно-злой",
      "Нейтрально-злой",
      "Хаотично-злой"
    ];

    const BACKGROUNDS = [
      "Бывший солдат",
      "Беглый ученик мага",
      "Потомок разорённого рода",
      "Странствующий торговец",
      "Сирота из портового города",
      "Отшельник из горного монастыря",
      "Охотник из пограничного леса"
    ];

    // CPython random.Random(int): MT19937 и выбор целых методом getrandbits.
    // С одинаковыми параметрами зерно воспроизводит результат и в настольной версии.
    class PythonRandom {
        constructor(seed) {
            this.state = new Uint32Array(624);
            let value = BigInt(seed);
            if (value < 0n) value = -value;
            const key = [];
            do {
                key.push(Number(value & 0xffffffffn));
                value >>= 32n;
            } while (value !== 0n);

            this.state[0] = 19650218;
            for (let i = 1; i < 624; i++) {
                const previous = this.state[i - 1];
                this.state[i] = (Math.imul(1812433253, previous ^ (previous >>> 30)) + i) >>> 0;
            }
            let i = 1;
            let j = 0;
            for (let k = Math.max(624, key.length); k > 0; k--) {
                const previous = this.state[i - 1];
                this.state[i] = ((this.state[i] ^ Math.imul(previous ^ (previous >>> 30), 1664525)) + key[j] + j) >>> 0;
                i++;
                j++;
                if (i === 624) { this.state[0] = this.state[623]; i = 1; }
                if (j === key.length) j = 0;
            }
            for (let k = 623; k > 0; k--) {
                const previous = this.state[i - 1];
                this.state[i] = ((this.state[i] ^ Math.imul(previous ^ (previous >>> 30), 1566083941)) - i) >>> 0;
                i++;
                if (i === 624) { this.state[0] = this.state[623]; i = 1; }
            }
            this.state[0] = 0x80000000;
            this.index = 624;
        }

        nextUint32() {
            if (this.index === 624) {
                for (let i = 0; i < 624; i++) {
                    const value = (this.state[i] & 0x80000000) | (this.state[(i + 1) % 624] & 0x7fffffff);
                    this.state[i] = this.state[(i + 397) % 624] ^ (value >>> 1) ^ ((value & 1) ? 0x9908b0df : 0);
                }
                this.index = 0;
            }
            let value = this.state[this.index++];
            value ^= value >>> 11;
            value ^= (value << 7) & 0x9d2c5680;
            value ^= (value << 15) & 0xefc60000;
            value ^= value >>> 18;
            return value >>> 0;
        }

        below(n) {
            const bits = 32 - Math.clz32(n);
            let result;
            do {
                result = this.nextUint32() >>> (32 - bits);
            } while (result >= n);
            return result;
        }

        randint(min, max) {
            return min + this.below(max - min + 1);
        }

        choice(values) {
            return values[this.below(values.length)];
        }
    }

    function randomSeed() {
        const words = new Uint32Array(2);
        if (globalThis.crypto?.getRandomValues) {
            globalThis.crypto.getRandomValues(words);
        } else {
            for (let i = 0; i < words.length; i++) words[i] = Math.floor(Math.random() * 0x100000000);
        }
        return ((BigInt(words[0]) << 32n) | BigInt(words[1])).toString();
    }

    function normalizeSeed(value) {
        const text = String(value ?? "").trim();
        if (!text) return randomSeed();
        if (!/^[+-]?\d+$/.test(text) || text.replace(/^[+-]/, "").length > 4300) {
            throw new Error("Введите целое число в поле «Зерно».");
        }
        return BigInt(text).toString();
    }

    function modifier(score) {
        return Math.floor((score - 10) / 2);
    }

    function roll4d6(rng) {
        const dice = Array.from({ length: 4 }, () => rng.randint(1, 6)).sort((a, b) => a - b);
        return dice[1] + dice[2] + dice[3];
    }

    function generateCharacter(options = {}) {
        const seed = normalizeSeed(options.seed);
        const rng = new PythonRandom(seed);
        const requestedRace = options.race || "";
        const requestedClass = options.charClass || "";
        const requestedLevel = options.level ?? 1;
        if (requestedRace && !Object.hasOwn(RACES, requestedRace)) throw new Error("Неизвестная раса.");
        if (requestedClass && !Object.hasOwn(CLASSES, requestedClass)) throw new Error("Неизвестный класс.");
        const level = requestedLevel === "random" ? rng.randint(1, 20) : Number(requestedLevel);
        if (!Number.isInteger(level) || level < 1 || level > 20) throw new Error("Уровень должен быть от 1 до 20.");

        const race = requestedRace || rng.choice(Object.keys(RACES));
        const charClass = requestedClass || rng.choice(Object.keys(CLASSES));
        const info = CLASSES[charClass];
        const raceInfo = RACES[race];
        const rolls = STATS.map(() => roll4d6(rng)).sort((a, b) => b - a);
        const stats = Object.fromEntries(info.priority.map((stat, index) => [stat, rolls[index]]));
        for (const [stat, bonus] of Object.entries(raceInfo.bonus)) stats[stat] += bonus;
        const con = modifier(stats["Телосложение"]);
        let hp = Math.max(1, info.die + con);
        for (let i = 1; i < level; i++) hp += Math.max(1, rng.randint(1, info.die) + con);
        const name = rng.choice(raceInfo.names[0]) + rng.choice(raceInfo.names[1]);
        const hero = {
            name, race, char_class: charClass, level,
            alignment: rng.choice(ALIGNMENTS),
            background: rng.choice(BACKGROUNDS),
            stats, hp, speed: raceInfo.speed, gear: [...info.gear]
        };
        return {
            hero, seed,
            parameters: { race: requestedRace, charClass: requestedClass, level: requestedLevel }
        };
    }

    window.Grimuar = Object.freeze({ STATS, RACES, CLASSES, ALIGNMENTS, BACKGROUNDS, generateCharacter, modifier });
})();
