# Книга рецептов · Практическая работа № 5

Вариант 2. Сверху выберите XML или базу данных (локально SQLite, в Docker PostgreSQL). Выбор действует и для записи, и для чтения. Дубликаты названий проверяются в пределах выбранного хранилища без учёта регистра и лишних пробелов. В базе можно менять и удалять рецепты. Поиск без перезагрузки проверяет название, ингредиенты и приготовление. Используется локальный Bootstrap.

Для примера скачайте [Сырники](examples/recipe.xml) и загрузите файл через форму. Данные хранятся в data/xml и db.sqlite3.

### Как открыть на Windows

Нужны Python 3.12–3.14 и интернет для первой установки. Распакуйте ZIP и дважды нажмите `start.cmd`. Сайт откроется в браузере на свободном порту. Оставьте окно запуска открытым. Для остановки нажмите Ctrl+C.

В Visual Studio 2022 выберите «Файл → Открыть → Папка», укажите папку с manage.py и откройте «Вид → Терминал». Выполните в этой папке

```powershell
python start.py
```

Если нужен постоянный адрес, используйте команды ниже и откройте [локальный сайт](http://127.0.0.1:8005/).

```powershell
python start.py --prepare
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8005
```

Запуск тестов после установки

```powershell
.\.venv\Scripts\python.exe manage.py test
```

### Docker и PostgreSQL

Из корня проекта в терминале с Docker Compose v2 выполните

```powershell
python prepare_env.py
docker compose config --quiet
docker compose up --build -d
docker compose logs web
docker compose exec web python manage.py test
```

Первая команда нужна один раз. Она создаёт .env со случайными ключом и паролем. Если .env уже есть, пропустите её. Для ручной настройки заполните копию .env.example. Переменные POSTGRES_DB, POSTGRES_USER и POSTGRES_PASSWORD задают базу и доступ. Сервис web подключается к db по внутренней сети на порту 5432, ждёт готовности БД, проводит миграции, собирает статику и запускает Waitress. Откройте http://127.0.0.1:8005/ после запуска. Для остановки выполните `docker compose down`. Именованные тома pgdata, static и files сохраняют базу, статику и файлы.

### Развёртывание

На сервере установите Docker с Compose. Настройте .env до первого запуска. Укажите домен в ALLOWED_HOSTS, APP_ENV=production и DEBUG=0. Ограничьте доступ к .env. Запустите контейнеры командами выше. Перенаправляйте запросы через свой HTTPS-прокси на 127.0.0.1:8005, сохраняя заголовок Host. Если прокси завершает TLS, настройте его для удаления входящего X-Forwarded-Proto и передачи собственного значения https, затем укажите в settings.py `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")` и HTTPS_ONLY=1 в .env. Проверьте `docker compose exec web python manage.py check --deploy`. Перед обновлением сделайте резервную копию базы и файлов. Затем повторите сборку и запуск. Не добавляйте .env в Git.

### Перенос данных из № 4

Закройте локальный сервер, скопируйте db.sqlite3 из папки работы № 4 в legacy/db.sqlite3 и запустите контейнеры. Выполните

```powershell
docker compose exec web python manage.py import_sqlite /app/legacy/db.sqlite3
docker compose exec web python manage.py shell -c "from recipes.models import Recipe; print(Recipe.objects.count())"
```

Проверьте записи во вкладке «База данных». Источник открывается только для чтения. Совпадающие названия пропускаются. Если запись некорректна, все изменения этой попытки отменяются. XML лежит отдельно. Для него используйте кнопку загрузки либо `docker compose cp ./data/xml/. web:/app/data/xml/` после создания папки в контейнере командой `docker compose exec web mkdir -p /app/data/xml`.
