"use strict";

const { STATS, RACES, CLASSES, generateCharacter, modifier } = window.Grimuar;
const STORAGE_KEY = "grimuar.2.1.archive";
const $ = id => document.getElementById(id);
const form = $("generator-form");
const raceInput = $("race");
const classInput = $("class");
const levelInput = $("level");
const seedInput = $("seed");
const helpDialog = $("help-dialog");
const deleteDialog = $("delete-dialog");
let current = null;
let pendingDelete = null;
let statusTimer;

function addOption(select, value, label) {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = label;
    select.append(option);
}

function initializeControls() {
    addOption(raceInput, "", "Случайно");
    for (const race of Object.keys(RACES)) addOption(raceInput, race, race);
    addOption(classInput, "", "Случайно");
    for (const charClass of Object.keys(CLASSES)) addOption(classInput, charClass, charClass);
    for (let level = 1; level <= 20; level++) addOption(levelInput, String(level), String(level));
    addOption(levelInput, "random", "Случайно");
}

function setStatus(message = "", error = false) {
    const status = $("status");
    clearTimeout(statusTimer);
    status.textContent = message;
    status.classList.toggle("error", error);
    status.setAttribute("role", error ? "alert" : "status");
    if (message && !error) {
        statusTimer = setTimeout(() => { status.textContent = ""; }, 5000);
    }
}

function makeElement(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
}

function setPortrait(element, hero) {
    window.GrimuarPortraits.draw(element, hero.race, hero.char_class);
    element.setAttribute("role", "img");
    element.setAttribute("aria-label", `Портрет: ${hero.race}, ${hero.char_class}`);
}

function renderHero() {
    if (!current) return;
    const { hero, seed } = current;
    $("hero-name").textContent = hero.name;
    $("hero-race").textContent = hero.race;
    $("hero-class").textContent = hero.char_class;
    $("hero-level").textContent = `уровень ${hero.level}`;
    $("hero-seed").textContent = `Зерно: ${seed}`;
    $("hero-hp").textContent = hero.hp;
    $("hero-speed").textContent = hero.speed;
    $("hero-alignment").textContent = hero.alignment;
    $("hero-background").textContent = hero.background;
    setPortrait($("hero-portrait"), hero);

    const cards = STATS.map(name => {
        const card = makeElement("div", "stat-card");
        const mod = modifier(hero.stats[name]);
        const modLabel = makeElement("span", "stat-modifier", ` (${mod >= 0 ? "+" : ""}${mod})`);
        modLabel.setAttribute("aria-label", `Модификатор ${mod >= 0 ? "+" : ""}${mod}`);
        const value = makeElement("strong", "stat-value", hero.stats[name]);
        value.append(modLabel);
        card.append(makeElement("span", "stat-name", name), value);
        return card;
    });
    $("stats-grid").replaceChildren(...cards);
    $("hero-gear").replaceChildren(...hero.gear.map(item => makeElement("li", "", item)));
    $("save-button").disabled = false;
    $("export-button").disabled = false;
}

function createHero(announce = true) {
    try {
        current = generateCharacter({
            race: raceInput.value,
            charClass: classInput.value,
            level: levelInput.value === "random" ? "random" : Number(levelInput.value),
            seed: seedInput.value
        });
        seedInput.removeAttribute("aria-invalid");
        renderHero();
        if (announce) {
            setStatus(`Создан персонаж «${current.hero.name}».`);
            if (matchMedia("(max-width: 800px)").matches) {
                $("hero-sheet").scrollIntoView({ block: "start", behavior: "auto" });
            }
        }
    } catch (error) {
        seedInput.setAttribute("aria-invalid", "true");
        setStatus(error.message, true);
        seedInput.focus();
    }
}

function validHero(hero) {
    return hero && typeof hero.name === "string" && hero.name.trim() &&
        Object.hasOwn(RACES, hero.race) && Object.hasOwn(CLASSES, hero.char_class) &&
        Number.isInteger(hero.level) && hero.level >= 1 && hero.level <= 20 &&
        typeof hero.alignment === "string" && typeof hero.background === "string" &&
        hero.stats && STATS.every(stat => Number.isInteger(hero.stats[stat]) && hero.stats[stat] >= 3 && hero.stats[stat] <= 20) &&
        Number.isInteger(hero.hp) && hero.hp > 0 && Number.isInteger(hero.speed) && hero.speed > 0 &&
        Array.isArray(hero.gear) && hero.gear.every(item => typeof item === "string");
}

function readArchive() {
    let raw;
    try {
        raw = localStorage.getItem(STORAGE_KEY);
    } catch {
        throw new Error("Локальное хранилище недоступно. Разрешите браузеру хранить данные сайта.");
    }
    if (raw === null) return [];
    let records;
    try { records = JSON.parse(raw); } catch { throw new Error("Данные архива повреждены. Запись отменена."); }
    if (!Array.isArray(records) || records.some(record => !record || typeof record.id !== "string" ||
        typeof record.seed !== "string" || !record.parameters || !validHero(record.hero))) {
        throw new Error("Данные архива несовместимы. Запись отменена.");
    }
    return records;
}

function writeArchive(records) {
    try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(records));
    } catch {
        throw new Error("Не удалось изменить архив. Проверьте доступность и свободное место в хранилище браузера.");
    }
}

function saveHero() {
    if (!current) return;
    try {
        const records = readArchive();
        const id = globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random().toString(36).slice(2)}`;
        const record = { id, ...current, savedAt: new Date().toISOString() };
        records.unshift(record);
        writeArchive(records);
        renderArchive();
        setStatus(`Персонаж «${current.hero.name}» сохранён.`);
    } catch (error) {
        setStatus(error.message, true);
    }
}

function openHero(id) {
    try {
        const record = readArchive().find(entry => entry.id === id);
        if (!record) throw new Error("Персонаж не найден в архиве.");
        current = { hero: record.hero, seed: record.seed, parameters: record.parameters };
        raceInput.value = record.parameters.race;
        classInput.value = record.parameters.charClass;
        levelInput.value = String(record.parameters.level);
        seedInput.value = record.seed;
        seedInput.removeAttribute("aria-invalid");
        location.hash = "generator";
        showPage();
        renderHero();
        setStatus(`Открыт персонаж «${record.hero.name}».`);
        $("hero-name").scrollIntoView({ block: "nearest", behavior: "auto" });
    } catch (error) {
        setStatus(error.message, true);
    }
}

function requestDelete(id) {
    try {
        const record = readArchive().find(entry => entry.id === id);
        if (!record) throw new Error("Персонаж не найден в архиве.");
        pendingDelete = id;
        $("delete-description").textContent = `Персонаж «${record.hero.name}» будет удалён из локального архива.`;
        deleteDialog.showModal();
        $("cancel-delete").focus();
    } catch (error) {
        setStatus(error.message, true);
    }
}

function deleteHero() {
    if (pendingDelete === null) return;
    const id = pendingDelete;
    try {
        const records = readArchive();
        if (!records.some(entry => entry.id === id)) throw new Error("Персонаж уже удалён.");
        writeArchive(records.filter(entry => entry.id !== id));
        renderArchive();
        setStatus("Персонаж удалён из архива.");
    } catch (error) {
        setStatus(error.message, true);
    } finally {
        deleteDialog.close();
        pendingDelete = null;
    }
}

function archiveCard(record) {
    const hero = record.hero;
    const card = makeElement("article", "panel archive-card");
    card.dataset.recordId = record.id;
    const top = makeElement("div", "archive-card-top");
    const picture = makeElement("div", "portrait archive-portrait");
    setPortrait(picture, hero);
    const info = makeElement("div", "archive-card-info");
    info.append(makeElement("h2", "", hero.name), makeElement("p", "", `${hero.race} · ${hero.char_class} · ур. ${hero.level}`));
    const time = new Date(record.savedAt);
    if (Number.isFinite(time.getTime())) {
        info.append(makeElement("p", "", time.toLocaleDateString("ru-RU") + " · " + time.toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit" })));
    }
    top.append(picture, info);
    const actions = makeElement("div", "archive-card-actions");
    const open = makeElement("button", "button button-secondary open-hero", "Открыть");
    const remove = makeElement("button", "button button-danger delete-hero", "Удалить");
    open.type = remove.type = "button";
    open.setAttribute("aria-label", `Открыть ${hero.name}`);
    remove.setAttribute("aria-label", `Удалить ${hero.name}`);
    open.addEventListener("click", () => openHero(record.id));
    remove.addEventListener("click", () => requestDelete(record.id));
    actions.append(open, remove);
    card.append(top, actions);
    return card;
}

function renderArchive() {
    const list = $("archive-list");
    const empty = $("archive-empty");
    try {
        const records = readArchive();
        $("archive-count").textContent = records.length;
        empty.hidden = records.length !== 0;
        empty.querySelector("h2").textContent = "Архив пока пуст";
        empty.querySelector("p").textContent = "Сгенерируйте персонажа и сохраните его в архив.";
        list.replaceChildren(...records.map(archiveCard));
    } catch (error) {
        $("archive-count").textContent = "—";
        list.replaceChildren();
        empty.hidden = false;
        empty.querySelector("h2").textContent = "Архив недоступен";
        empty.querySelector("p").textContent = error.message;
        setStatus(error.message, true);
    }
}

function exportHero() {
    if (!current) return;
    let url;
    try {
        const blob = new Blob([JSON.stringify(current.hero, null, 2)], { type: "application/json;charset=utf-8" });
        url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = `${current.hero.name}.json`;
        document.body.append(link);
        link.click();
        link.remove();
        setStatus(`Подготовлен JSON персонажа «${current.hero.name}».`);
    } catch (error) {
        setStatus(`Не удалось экспортировать персонажа: ${error.message}`, true);
    } finally {
        if (url) setTimeout(() => URL.revokeObjectURL(url), 1000);
    }
}

function showPage() {
    const archive = location.hash === "#archive";
    $("generator-page").hidden = archive;
    $("archive-page").hidden = !archive;
    $("nav-generator").toggleAttribute("aria-current", !archive);
    $("nav-archive").toggleAttribute("aria-current", archive);
    (archive ? $("nav-archive") : $("nav-generator")).setAttribute("aria-current", "page");
    if (archive) renderArchive();
}

function showHelp() {
    if (!helpDialog.open && !deleteDialog.open) helpDialog.showModal();
}

initializeControls();
form.addEventListener("submit", event => { event.preventDefault(); createHero(); });
$("save-button").addEventListener("click", saveHero);
$("export-button").addEventListener("click", exportHero);
$("help-button").addEventListener("click", showHelp);
$("close-help").addEventListener("click", () => helpDialog.close());
$("understood-help").addEventListener("click", () => helpDialog.close());
$("cancel-delete").addEventListener("click", () => deleteDialog.close());
$("confirm-delete").addEventListener("click", deleteHero);
deleteDialog.addEventListener("close", () => { pendingDelete = null; });
document.addEventListener("keydown", event => {
    if (event.key === "F1") { event.preventDefault(); showHelp(); }
});
window.addEventListener("hashchange", showPage);
window.addEventListener("storage", event => { if (event.key === STORAGE_KEY || event.key === null) renderArchive(); });
createHero(false);
renderArchive();
showPage();
