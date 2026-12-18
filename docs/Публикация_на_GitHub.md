# Подготовка «Гримуар 2.1» к публикации на GitHub

## Состояние до подтверждения публикации

- Название будущего репозитория — `grimuar-character-generator`.
- Локальный репозиторий инициализирован в существующей папке проекта, начальная ветка — `main`.
- Git for Windows и Git Credential Manager установлены. Список сохранённых аккаунтов GitHub в менеджере учётных данных пуст. GitHub CLI (`gh`) не установлен. Состояние входа на сайт GitHub в пользовательском браузере не проверялось.
- В репозиторий подготовлены исходники настольной и браузерной версий, актуальные документы и готовый EXE в `web/downloads/Grimuar.exe`.
- Локальная SQLite-база, резервные копии, результаты сборки в `dist/`, экспорты и исторические материалы исключены правилами `.gitignore`. Все эти файлы сохранены в локальном проекте.
- Workflow для GitHub Pages находится в `.github/workflows/pages.yml`. Он размещает только HTML, CSS, JavaScript, ресурсы и готовый EXE.

На этапе подготовки удалённый репозиторий, коммиты и push отсутствовали. После подтверждения владельца создан публичный репозиторий [derevo11/grimuar-character-generator](https://github.com/derevo11/grimuar-character-generator).

## 1. Авторизация GitHub на Windows

Откройте обычный PowerShell в своём пользовательском сеансе. Для входа в аккаунт можно использовать уже установленный Git Credential Manager.

```powershell
git credential-manager github login --browser
git credential-manager github list
```

Завершите вход в открывшемся браузере. Вторая команда покажет известные аккаунты. Пароль или токен вводится только через интерфейс авторизации, в проекте они не хранятся.

Проверка имени и почты автора будущего коммита:

```powershell
git config --get user.name
git config --get user.email
```

## 2. Создание удалённого репозитория

После подтверждения:

1. Войдите в [GitHub](https://github.com/) и откройте [создание репозитория](https://github.com/new).
2. Укажите имя `grimuar-character-generator` и описание, например «Гримуар 2.1 — генератор персонажей фэнтезийной RPG».
3. Видимость репозитория выберите согласно согласованному решению. Для публичного проекта на GitHub Free Pages доступен в публичном репозитории. Публикация Pages из приватного репозитория зависит от тарифа GitHub и сама страница может быть доступна публично. [Условия GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).
4. Создайте пустой репозиторий без автоматического README и .gitignore, поскольку они подготовлены локально.

## 3. Подключение и первый commit

В корневом каталоге проекта после отдельного разрешения на commit и push:

```powershell
$owner = Read-Host "Имя аккаунта или организации GitHub"
git remote add origin "https://github.com/$owner/grimuar-character-generator.git"
git remote -v
git -c core.quotepath=false status --short --untracked-files=all
```

Проверьте список. В нём должны быть `.github/workflows/pages.yml`, актуальные исходники, документы и `web/downloads/Grimuar.exe`. Локальные БД и резервные копии должны отсутствовать.

```powershell
git add -- .gitignore README.md .github/workflows/pages.yml build_exe.bat start.bat version_info.txt character.py cli.py database.py export_file.py gui.py portraits.py schema.sql test_character.py docs web
git -c core.quotepath=false diff --cached --name-only
git commit -m "Подготовить Гримуар 2.1 к публикации"
git push -u origin main
```

## 4. Включение GitHub Pages

1. Откройте репозиторий на GitHub и перейдите в **Settings → Pages**.
2. В разделе **Build and deployment** выберите источник **GitHub Actions**. Выбор ветки и папки `docs` не требуется.
3. Перейдите на вкладку **Actions**, выберите workflow «Публикация браузерной версии» и нажмите **Run workflow** для ветки `main`, если автоматическое размещение ещё не произошло.
4. Дождитесь успешного завершения заданий подготовки и публикации. Адрес сайта отображается в настройках Pages и в результате задания публикации.
5. Проверьте открытие страницы, генерацию персонажа, архив, экспорт JSON и скачивание Windows-версии.

Ожидаемый адрес сайта — `https://<логин>.github.io/grimuar-character-generator/`. Папка `web` размещается как корень сайта, поэтому дополнительный путь `/web/` не нужен. При следующих изменениях `web/` в ветке `main` workflow запускается автоматически.

Официальные инструкции GitHub: [настройка источника Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site), [создание сайта](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site), [подключение удалённого репозитория](https://docs.github.com/en/get-started/git-basics/managing-remote-repositories).

## Результаты контрольной проверки готовности (18.12.2026)

| Проверка | Результат |
|---|---|
| Git for Windows | 2.56.1; локальная ветка `main` создана |
| Git Credential Manager | 2.9.1; список сохранённых аккаунтов пуст |
| Состояние репозитория | 0 коммитов, индекс пуст, удалённый репозиторий не подключён |
| Состав будущего репозитория | 44 файла, включая оба приложения, документацию и workflow |
| `.gitignore` | База, резервные копии, локальная сборка `dist/`, исторические файлы и рабочий документ передачи команды исключены |
| Служебные и пользовательские файлы | Проверены правила для SQLite WAL, экспортируемых JSON/TXT, каталогов экспорта, `.env`, временных файлов |
| Подготовка сайта | Shell-команды workflow выполнены локально с кодом 0; в артефакте 8 файлов |
| Относительные пути | Все 7 ссылок из HTML и CSS разрешаются внутри артефакта |
| Проверка подкаталога сайта | Chrome открыл локальный `/grimuar-character-generator/`, отобразил персонажа, шесть характеристик и SVG-портрет |
| Доступность файлов | Все 8 опубликованных ресурсов возвращают HTTP 200 в локальной имитации GitHub Pages |
| EXE | `web/downloads/Grimuar.exe` побайтово совпадает с `dist/Grimuar.exe`; SHA-256 `1026e988a8f4e9c54caf011a885cbd567c0ff27e1d22312217f93ab972012a9b` |
| Ссылки документации | Все относительные Markdown-ссылки проверены на наличие целевых файлов в будущем репозитории |

Workflow проверен по официальному шаблону и результату локального выполнения его shell-команд. Реальный запуск GitHub Actions и размещение на GitHub Pages ещё не проводились, так как требуется создание репозитория и отдельное разрешение на commit и push. Функции приложений и готовый EXE не изменялись. Полная техническая проверка приложений ранее зафиксирована в финальном отчёте и `web/README.md`.
