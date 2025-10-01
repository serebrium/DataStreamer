# 🚀 Инструкция по тестированию и запуску DataStreamer

## 📋 Быстрый старт

### Вариант 1: Запуск через Docker (рекомендуется)

```bash
# 1. Запустить все сервисы
docker-compose up -d

# 2. Проверить статус
docker-compose ps

# 3. Посмотреть логи
docker-compose logs -f app

# 4. Открыть приложение
# Перейти на http://localhost:5001
```

### Вариант 2: Локальный запуск (для разработки)

```bash
# 1. Установить зависимости
pip3 install pandas plotly psycopg2-binary reportlab streamlit

# 2. Запустить приложение
streamlit run app.py

# 3. Открыть в браузере
# Приложение автоматически откроется на http://localhost:8501
```

**⚠️ Примечание:** В локальном режиме функции работы с БД будут недоступны.

---

## 🧪 Запуск тестов

### Комплексное тестирование

```bash
# Запустить все тесты
python3 test_suite.py
```

### Ожидаемый результат

```
✅ Структура файлов: 100%
✅ Data Manager: 100%
✅ Analytics: 100%
✅ Translations: 100%
✅ PDF Generator: 100%
⚠️  База данных: 66.7% (нормально без Docker)
✅ Docker конфигурация: 100%

ИТОГО: 97.7% успешности
```

---

## 🔧 Устранение неполадок

### Проблема: Порт 5432 уже занят

**Решение 1:** Изменить порт в `docker-compose.yml`
```yaml
ports:
  - "5433:5432"  # Вместо 5432:5432
```

**Решение 2:** Остановить другой PostgreSQL
```bash
# macOS
brew services stop postgresql

# Linux
sudo systemctl stop postgresql
```

### Проблема: Ошибка при импорте модулей

**Решение:** Установить зависимости
```bash
pip3 install -r requirements.txt
# или
pip3 install pandas plotly psycopg2-binary reportlab streamlit
```

### Проблема: База данных не инициализируется

**Решение:** Пересоздать контейнеры
```bash
docker-compose down -v  # -v удалит volumes
docker-compose up -d
```

---

## 📊 Проверка работоспособности

### Шаг 1: Проверка Docker контейнеров

```bash
docker-compose ps
```

Должны работать оба сервиса:
- `datastreamer-db-1` (PostgreSQL)
- `datastreamer-app-1` (Streamlit)

### Шаг 2: Проверка базы данных

```bash
# Подключиться к БД
docker-compose exec db psql -U postgres -d smartsheet

# Проверить таблицы
\dt

# Должны быть видны:
# - tasks
# - periods
# - archived_production
# - archives
# - change_history

# Выйти
\q
```

### Шаг 3: Проверка приложения

1. Открыть http://localhost:5001
2. Проверить переключение языка (RU/PL)
3. Попробовать добавить тестовую запись
4. Проверить вкладку "Аналитика"
5. Проверить вкладку "Задачи"

---

## 📝 Полезные команды Docker

```bash
# Запуск
docker-compose up -d

# Остановка
docker-compose down

# Остановка с удалением данных
docker-compose down -v

# Просмотр логов
docker-compose logs -f

# Только логи приложения
docker-compose logs -f app

# Только логи БД
docker-compose logs -f db

# Перезапуск приложения
docker-compose restart app

# Пересборка после изменений
docker-compose up -d --build
```

---

## 🗄️ Работа с базой данных

### Подключение к PostgreSQL

```bash
# Через Docker
docker-compose exec db psql -U postgres -d smartsheet

# Локально (если PostgreSQL установлен)
psql -h localhost -p 5432 -U postgres -d smartsheet
# Пароль: pass
```

### Полезные SQL команды

```sql
-- Посмотреть все таблицы
\dt

-- Посмотреть структуру таблицы
\d tasks

-- Посмотреть все задачи
SELECT * FROM tasks;

-- Посмотреть все периоды
SELECT * FROM periods;

-- Очистить все задачи
TRUNCATE TABLE tasks;

-- Посмотреть историю изменений
SELECT * FROM change_history ORDER BY timestamp DESC LIMIT 10;
```

---

## 📦 Экспорт и импорт данных

### Экспорт данных из приложения

1. Открыть раздел "⚙️ Настройки"
2. Выбрать формат экспорта (CSV/JSON/PDF)
3. Нажать кнопку экспорта
4. Скачать файл

### Импорт данных в приложение

1. Открыть "📊 Главная панель"
2. Нажать "Импорт CSV"
3. Выбрать CSV файл с правильными колонками:
   - Nr, Sekcja, Mokre_netto, Suche_netto, Kolor, Pojemnik

### Резервное копирование БД

```bash
# Создать dump
docker-compose exec db pg_dump -U postgres smartsheet > backup.sql

# Восстановить из dump
docker-compose exec -T db psql -U postgres smartsheet < backup.sql
```

---

## 🎨 Кастомизация

### Изменить порт приложения

В `docker-compose.yml`:
```yaml
app:
  ports:
    - "8080:5000"  # Вместо 5001:5000
```

### Изменить пароль БД

В `docker-compose.yml`:
```yaml
db:
  environment:
    POSTGRES_PASSWORD: your_secure_password

app:
  environment:
    DATABASE_URL: postgresql://postgres:your_secure_password@db:5432/smartsheet
```

### Добавить свои переводы

Отредактировать файл `utils/translations.py`:
```python
translations = {
    'ru': {...},
    'pl': {...},
    'en': {  # Добавить английский
        'dashboard_title': 'Production Data',
        ...
    }
}
```

---

## 📈 Мониторинг

### Проверка использования ресурсов

```bash
# Статистика контейнеров
docker stats

# Использование дискового пространства
docker system df

# Размер volumes
docker volume ls
```

### Логи приложения

```bash
# Последние 100 строк
docker-compose logs --tail=100 app

# В реальном времени
docker-compose logs -f app

# С временными метками
docker-compose logs -t app
```

---

## 🔒 Безопасность

### Для production использования:

1. **Изменить пароли БД**
   ```yaml
   POSTGRES_PASSWORD: <strong_password>
   ```

2. **Использовать переменные окружения**
   ```bash
   # Создать .env файл
   POSTGRES_PASSWORD=your_secure_password
   DATABASE_URL=postgresql://postgres:${POSTGRES_PASSWORD}@db:5432/smartsheet
   ```

3. **Настроить firewall**
   ```bash
   # Закрыть прямой доступ к PostgreSQL
   # Оставить открытым только порт приложения
   ```

4. **Использовать HTTPS**
   - Настроить reverse proxy (nginx)
   - Получить SSL сертификат (Let's Encrypt)

---

## ❓ FAQ

### Q: Приложение не запускается
A: Проверьте:
1. Docker запущен: `docker ps`
2. Порты не заняты: `lsof -i :5001`
3. Логи: `docker-compose logs app`

### Q: База данных пустая
A: Проверьте:
1. Таблицы созданы: `docker-compose exec db psql -U postgres -d smartsheet -c '\dt'`
2. init.sql применен: проверьте логи БД

### Q: Не работают задачи/периоды
A: Это функции БД. Убедитесь:
1. Запущены через Docker: `docker-compose up -d`
2. DATABASE_URL установлен: проверьте docker-compose.yml

### Q: Ошибка при генерации PDF
A: Проверьте:
1. Установлен reportlab: `pip3 install reportlab`
2. Есть данные для экспорта
3. Достаточно места на диске

---

## 📞 Поддержка

При возникновении проблем:

1. Проверьте этот файл
2. Посмотрите `TESTING_REPORT.md`
3. Запустите `python3 test_suite.py`
4. Проверьте логи: `docker-compose logs`

---

**Обновлено:** 30 сентября 2025
## 🗄️ Кеширование: как работает и как очистить

- Все функции чтения данных используют `st.cache_data(ttl=300)` (например, `_fetch_all_tasks()` и `_fetch_periods()`), что уменьшает нагрузку на БД.
- После операций записи соответствующие менеджеры вызывают точечную инвалидацию через `cached_function.clear()`.
- При необходимости вручную сбросить кэш можно импортировать нужную функцию и вызвать `clear()`, например:
  ```python
  from utils.task_manager import _fetch_all_tasks
  _fetch_all_tasks.clear()
  ```

## 🔐 Переменные окружения и secrets

- Основной источник параметров — файл `.env` (см. шаблон `.env.example`). Главное значение: `DATABASE_URL`.
- При запуске в Streamlit Cloud или проде используйте `.streamlit/secrets.toml`. Приоритет загрузки: `.env` → `st.secrets` → Runtime ошибка.
- Дополнительно можно указать резервный `DATABASE_URL` в `secrets.toml`, чтобы приложение стартовало даже без `.env`.

## 👥 Аутентификация: где настраиваются пользователи

- Авторизация реализована через `streamlit-authenticator` в модуле `security/auth.py`.
- Пользователи, cookie и ключ подписи задаются в `.streamlit/secrets.toml` (каждый пароль — bcrypt-хэш).
- Для обновления списка пользователей измените массив `credentials.users` и перезапустите приложение. Кнопка выхода доступна в сайдбаре.

## ✅ CI: что запускается в GitHub Actions

- Workflow `.github/workflows/ci.yml` запускается на `push` и `pull_request`.
- Поднимается сервис Postgres 16, экспортируется `DATABASE_URL` и, при наличии, выполняется `init.sql`.
- Выполняются шаги: `pip install`, форматирование `black --check`, линт `flake8`, статический анализ `mypy --ignore-missing-imports`, затем `pytest -q`.
- При падении пайплайна смотрите логи конкретного шага — сообщения содержат исходную команду и текст ошибки.
