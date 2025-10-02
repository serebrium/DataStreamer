#!/usr/bin/env python3
"""
Комплексный набор тестов для проекта DataStreamer
Тестирование всех модулей и функциональности
"""

import sys
import os
import pandas as pd
import datetime
from io import StringIO

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class TestResults:
    def __init__(self):
        self.tests = []
        self.passed = 0
        self.failed = 0

    def add_test(self, name, status, message=""):
        self.tests.append({"name": name, "status": status, "message": message})
        if status == "PASSED":
            self.passed += 1
        else:
            self.failed += 1

    def print_report(self):
        print("\n" + "=" * 80)
        print(" ОТЧЕТ О ТЕСТИРОВАНИИ ".center(80, "="))
        print("=" * 80 + "\n")

        for test in self.tests:
            status_icon = "✅" if test["status"] == "PASSED" else "❌"
            print(f"{status_icon} {test['name']}: {test['status']}")
            if test["message"]:
                print(f"   📝 {test['message']}")

        print("\n" + "=" * 80)
        print(f"Всего тестов: {len(self.tests)}")
        print(f"Успешно: {self.passed} ✅")
        print(f"Провалено: {self.failed} ❌")
        print(
            f"Процент успешности: {(self.passed/len(self.tests)*100):.1f}%"
            if self.tests
            else "N/A"
        )
        print("=" * 80 + "\n")


def test_data_manager():
    """Тестирование DataManager"""
    results = TestResults()

    try:
        from utils.data_manager import DataManager

        results.add_test("Импорт DataManager", "PASSED")
    except Exception as e:
        results.add_test("Импорт DataManager", "FAILED", str(e))
        return results

    # Test initialization
    try:
        dm = DataManager()
        results.add_test("Инициализация DataManager", "PASSED")
    except Exception as e:
        results.add_test("Инициализация DataManager", "FAILED", str(e))
        return results

    # Test get_data
    try:
        data = dm.get_data()
        if isinstance(data, pd.DataFrame):
            results.add_test(
                "Получение данных", "PASSED", f"Загружено {len(data)} записей"
            )
        else:
            results.add_test("Получение данных", "FAILED", "Неверный тип данных")
    except Exception as e:
        results.add_test("Получение данных", "FAILED", str(e))

    # Test add_record
    try:
        test_record = {
            "Nr": 999,
            "Sekcja": "TEST",
            "Mokre_netto": 100.5,
            "Suche_netto": 80.3,
            "Kolor": "RED",
            "Pojemnik": "TEST-001",
        }
        dm.add_record(test_record)
        data = dm.get_data()
        if len(data[data["Nr"] == 999]) > 0:
            results.add_test("Добавление записи", "PASSED")
        else:
            results.add_test(
                "Добавление записи", "FAILED", "Запись не найдена после добавления"
            )
    except Exception as e:
        results.add_test("Добавление записи", "FAILED", str(e))

    # Test filter_data
    try:
        filtered = dm.filter_data(section="TEST")
        if isinstance(filtered, pd.DataFrame):
            results.add_test(
                "Фильтрация данных", "PASSED", f"Найдено {len(filtered)} записей"
            )
        else:
            results.add_test("Фильтрация данных", "FAILED", "Неверный тип результата")
    except Exception as e:
        results.add_test("Фильтрация данных", "FAILED", str(e))

    # Test change history
    try:
        history = dm.get_change_history()
        if isinstance(history, list):
            results.add_test(
                "История изменений", "PASSED", f"Записей в истории: {len(history)}"
            )
        else:
            results.add_test("История изменений", "FAILED", "Неверный формат истории")
    except Exception as e:
        results.add_test("История изменений", "FAILED", str(e))

    return results


def test_analytics():
    """Тестирование Analytics"""
    results = TestResults()

    try:
        from utils.analytics import Analytics

        results.add_test("Импорт Analytics", "PASSED")
    except Exception as e:
        results.add_test("Импорт Analytics", "FAILED", str(e))
        return results

    # Test initialization
    try:
        analytics = Analytics()
        results.add_test("Инициализация Analytics", "PASSED")
    except Exception as e:
        results.add_test("Инициализация Analytics", "FAILED", str(e))
        return results

    # Create test data
    test_data = pd.DataFrame(
        {
            "Nr": [1, 2, 3, 4, 5],
            "Sekcja": ["A", "A", "B", "B", "C"],
            "Mokre_netto": [100, 150, 200, 120, 180],
            "Suche_netto": [80, 120, 160, 96, 144],
            "Kolor": ["Red", "Blue", "Red", "Green", "Blue"],
            "Pojemnik": ["P1", "P2", "P1", "P3", "P2"],
        }
    )

    # Test section analysis
    try:
        section_data = analytics.get_section_analysis(test_data)
        if isinstance(section_data, pd.DataFrame) and not section_data.empty:
            results.add_test(
                "Анализ по секциям", "PASSED", f"Секций: {len(section_data)}"
            )
        else:
            results.add_test("Анализ по секциям", "FAILED", "Пустой результат")
    except Exception as e:
        results.add_test("Анализ по секциям", "FAILED", str(e))

    # Test color analysis
    try:
        color_data = analytics.get_color_analysis(test_data)
        if isinstance(color_data, pd.DataFrame):
            results.add_test("Анализ по цветам", "PASSED", f"Цветов: {len(color_data)}")
        else:
            results.add_test("Анализ по цветам", "FAILED", "Неверный формат")
    except Exception as e:
        results.add_test("Анализ по цветам", "FAILED", str(e))

    # Test container analysis
    try:
        container_data = analytics.get_container_analysis(test_data)
        if isinstance(container_data, pd.DataFrame):
            results.add_test(
                "Анализ контейнеров", "PASSED", f"Контейнеров: {len(container_data)}"
            )
        else:
            results.add_test("Анализ контейнеров", "FAILED", "Неверный формат")
    except Exception as e:
        results.add_test("Анализ контейнеров", "FAILED", str(e))

    # Test summary stats
    try:
        stats = analytics.get_summary_stats(test_data)
        if isinstance(stats, dict) and "total_records" in stats:
            results.add_test(
                "Сводная статистика", "PASSED", f"Записей: {stats['total_records']}"
            )
        else:
            results.add_test("Сводная статистика", "FAILED", "Неверный формат")
    except Exception as e:
        results.add_test("Сводная статистика", "FAILED", str(e))

    # Test efficiency calculation
    try:
        efficiency = analytics.calculate_efficiency(test_data)
        if isinstance(efficiency, pd.DataFrame):
            results.add_test("Расчет эффективности", "PASSED")
        else:
            results.add_test("Расчет эффективности", "FAILED", "Неверный формат")
    except Exception as e:
        results.add_test("Расчет эффективности", "FAILED", str(e))

    return results


def test_translations():
    """Тестирование модуля переводов"""
    results = TestResults()

    try:
        from utils.translations import get_text, set_language, get_available_languages

        results.add_test("Импорт Translations", "PASSED")
    except Exception as e:
        results.add_test("Импорт Translations", "FAILED", str(e))
        return results

    # Test available languages
    try:
        langs = get_available_languages()
        if isinstance(langs, dict) and "ru" in langs and "pl" in langs:
            results.add_test("Доступные языки", "PASSED", f"Языков: {len(langs)}")
        else:
            results.add_test("Доступные языки", "FAILED", "Неверный формат")
    except Exception as e:
        results.add_test("Доступные языки", "FAILED", str(e))

    # Test set language
    try:
        set_language("ru")
        text_ru = get_text("dashboard_title")

        set_language("pl")
        text_pl = get_text("dashboard_title")

        if text_ru != text_pl:
            results.add_test(
                "Переключение языков", "PASSED", f"RU: '{text_ru}', PL: '{text_pl}'"
            )
        else:
            results.add_test("Переключение языков", "FAILED", "Тексты совпадают")
    except Exception as e:
        results.add_test("Переключение языков", "FAILED", str(e))

    # Test missing translation
    try:
        missing_text = get_text("non_existent_key")
        if missing_text == "non_existent_key":
            results.add_test("Обработка отсутствующих ключей", "PASSED")
        else:
            results.add_test(
                "Обработка отсутствующих ключей", "FAILED", "Неверная обработка"
            )
    except Exception as e:
        results.add_test("Обработка отсутствующих ключей", "FAILED", str(e))

    return results


def test_pdf_generator():
    """Тестирование PDF генератора"""
    results = TestResults()

    try:
        from utils.pdf_generator import PDFGenerator

        results.add_test("Импорт PDFGenerator", "PASSED")
    except Exception as e:
        results.add_test("Импорт PDFGenerator", "FAILED", str(e))
        return results

    # Test initialization
    try:
        pdf_gen = PDFGenerator(language="ru")
        results.add_test("Инициализация PDFGenerator (RU)", "PASSED")

        pdf_gen_pl = PDFGenerator(language="pl")
        results.add_test("Инициализация PDFGenerator (PL)", "PASSED")
    except Exception as e:
        results.add_test("Инициализация PDFGenerator", "FAILED", str(e))
        return results

    # Test PDF generation
    try:
        test_data = pd.DataFrame(
            {
                "Nr": [1, 2, 3],
                "Sekcja": ["A", "B", "C"],
                "Mokre_netto": [100, 150, 200],
                "Suche_netto": [80, 120, 160],
                "Kolor": ["Red", "Blue", "Green"],
                "Pojemnik": ["P1", "P2", "P3"],
            }
        )

        summary_stats = {
            "total_records": 3,
            "total_wet": 450,
            "total_dry": 360,
            "unique_sections": 3,
        }

        pdf_data = pdf_gen.generate_report(
            data=test_data,
            summary_stats=summary_stats,
            include_summary=True,
            include_table=True,
        )

        if isinstance(pdf_data, bytes) and len(pdf_data) > 0:
            results.add_test("Генерация PDF", "PASSED", f"Размер: {len(pdf_data)} байт")
        else:
            results.add_test("Генерация PDF", "FAILED", "Пустой или неверный PDF")
    except Exception as e:
        results.add_test("Генерация PDF", "FAILED", str(e))

    return results


def test_database_setup():
    """Тестирование настройки базы данных"""
    results = TestResults()

    # Check if DATABASE_URL is set
    db_url = os.environ.get("DATABASE_URL")
    if db_url:
        results.add_test("Переменная DATABASE_URL", "PASSED", "Установлена")
    else:
        results.add_test(
            "Переменная DATABASE_URL",
            "FAILED",
            "Не установлена (нужна для работы с БД)",
        )
        # Don't return, continue with other tests

    # Check if db_manager can be imported
    try:
        from utils.db_manager import DatabaseManager

        results.add_test("Импорт DatabaseManager", "PASSED")

        # Only test connection if DATABASE_URL is set
        if db_url:
            try:
                db = DatabaseManager()
                results.add_test("Инициализация DatabaseManager", "PASSED")
            except Exception as e:
                results.add_test("Инициализация DatabaseManager", "FAILED", str(e))
    except Exception as e:
        results.add_test("Импорт DatabaseManager", "FAILED", str(e))

    # Check init.sql exists
    init_sql_path = os.path.join(os.path.dirname(__file__), "init.sql")
    if os.path.exists(init_sql_path):
        with open(init_sql_path, "r") as f:
            content = f.read()
            if len(content) > 100:
                results.add_test(
                    "Скрипт init.sql", "PASSED", f"Размер: {len(content)} символов"
                )
            else:
                results.add_test(
                    "Скрипт init.sql", "FAILED", "Пустой или слишком короткий"
                )
    else:
        results.add_test("Скрипт init.sql", "FAILED", "Файл не найден")

    return results


def test_docker_config():
    """Тестирование Docker конфигурации"""
    results = TestResults()

    # Check Dockerfile
    dockerfile_path = os.path.join(os.path.dirname(__file__), "Dockerfile")
    if os.path.exists(dockerfile_path):
        with open(dockerfile_path, "r") as f:
            content = f.read()
            if "streamlit" in content.lower():
                results.add_test("Dockerfile", "PASSED", "Найден и содержит Streamlit")
            else:
                results.add_test("Dockerfile", "FAILED", "Не содержит Streamlit")
    else:
        results.add_test("Dockerfile", "FAILED", "Файл не найден")

    # Check docker-compose.yml
    compose_path = os.path.join(os.path.dirname(__file__), "docker-compose.yml")
    if os.path.exists(compose_path):
        with open(compose_path, "r") as f:
            content = f.read()
            checks = {
                "PostgreSQL": "postgres" in content.lower(),
                "База данных smartsheet": "smartsheet" in content.lower(),
                "Init script": "init.sql" in content,
                "App service": "app:" in content or "app :" in content,
            }

            for check_name, check_result in checks.items():
                if check_result:
                    results.add_test(f"Docker-compose: {check_name}", "PASSED")
                else:
                    results.add_test(
                        f"Docker-compose: {check_name}", "FAILED", "Не найдено"
                    )
    else:
        results.add_test("docker-compose.yml", "FAILED", "Файл не найден")

    return results


def test_file_structure():
    """Тестирование структуры файлов"""
    results = TestResults()

    required_files = {
        "app.py": "Главный файл приложения",
        "pyproject.toml": "Файл зависимостей",
        "Dockerfile": "Docker конфигурация",
        "docker-compose.yml": "Docker Compose конфигурация",
        "init.sql": "SQL скрипт инициализации",
        "utils/data_manager.py": "Менеджер данных",
        "utils/analytics.py": "Модуль аналитики",
        "utils/task_manager.py": "Менеджер задач",
        "utils/period_manager.py": "Менеджер периодов",
        "utils/translations.py": "Модуль переводов",
        "utils/pdf_generator.py": "Генератор PDF",
        "utils/db_manager.py": "Менеджер БД",
        "data/production_data.csv": "Файл данных",
        "data/app_config.json": "Конфигурация приложения",
    }

    project_root = os.path.dirname(__file__)

    for file_path, description in required_files.items():
        full_path = os.path.join(project_root, file_path)
        if os.path.exists(full_path):
            size = os.path.getsize(full_path)
            results.add_test(
                f"Файл: {file_path}", "PASSED", f"{description} ({size} байт)"
            )
        else:
            results.add_test(
                f"Файл: {file_path}", "FAILED", f"{description} - не найден"
            )

    return results


def main():
    """Главная функция запуска тестов"""
    print("\n" + "🚀 ЗАПУСК КОМПЛЕКСНОГО ТЕСТИРОВАНИЯ ".center(80, "="))
    print("=" * 80 + "\n")

    all_results = TestResults()

    # Run all tests
    test_suites = [
        ("📁 Структура файлов", test_file_structure),
        ("📊 Data Manager", test_data_manager),
        ("📈 Analytics", test_analytics),
        ("🌍 Translations", test_translations),
        ("📄 PDF Generator", test_pdf_generator),
        ("🗄️  База данных", test_database_setup),
        ("🐳 Docker конфигурация", test_docker_config),
    ]

    for suite_name, test_func in test_suites:
        print(f"\n{suite_name}")
        print("-" * 80)
        results = test_func()
        results.print_report()

        # Merge results
        all_results.tests.extend(results.tests)
        all_results.passed += results.passed
        all_results.failed += results.failed

    # Final report
    print("\n" + "=" * 80)
    print(" ИТОГОВЫЙ ОТЧЕТ ".center(80, "="))
    print("=" * 80)
    print(f"\n{'Категория':<40} {'Пройдено':<15} {'Провалено':<15}")
    print("-" * 80)

    for suite_name, _ in test_suites:
        suite_tests = [
            t
            for t in all_results.tests
            if any(s in t["name"] for s in suite_name.split())
        ]
        passed = sum(1 for t in suite_tests if t["status"] == "PASSED")
        failed = sum(1 for t in suite_tests if t["status"] == "FAILED")
        print(f"{suite_name:<40} {passed:<15} {failed:<15}")

    print("-" * 80)
    print(f"{'ИТОГО':<40} {all_results.passed:<15} {all_results.failed:<15}")
    print(
        f"{'Процент успешности:':<40} {(all_results.passed/len(all_results.tests)*100):.1f}%"
    )
    print("=" * 80 + "\n")

    # Return exit code
    return 0 if all_results.failed == 0 else 1


if __name__ == "__main__":
    exit(main())
