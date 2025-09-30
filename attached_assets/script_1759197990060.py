import pandas as pd
import json

# Создание исходной таблицы на основе данных из файла
data = {
    'Nr': [1, 2, 3, 4, 5, 1, 2, 3, 4, 5, 6, 7, 8],
    'Sekcja': ['Główna', 'Główna', 'Główna', 'Główna', 'Główna', 
               'Boczna', 'Boczna', 'Boczna', 'Boczna', 'Boczna', 'Boczna', 'Boczna', 'Boczna'],
    'Mokre_netto': [3210, 3240, 3270, 2830, 2820, 2290, 0, 2440, 2530, 2570, 2610, 2555, 2550],
    'Suche_netto': [2950, 2970, 2925, 2580, 2510, 2100, 2100, 2110, 2245, 2365, 2405, 2340, 0],
    'Kolor': ['Biały', 'Biały', 'Biały', 'Biały', 'Biały', 
              '', '', '', '', 'Brązowe', 'Brązowe', 'Brązowe', 'Biały'],
    'Pojemnik': ['Boks', 'Boks', 'Boks', 'MW4', 'MW4', 
                 'MW1', 'MW1', '', '', 'WW1', 'WW1', 'WW1', 'Susz']
}

df = pd.DataFrame(data)

# Сохранение основной таблицы данных
df.to_csv('production_data.csv', index=False, encoding='utf-8')

print("Основная таблица данных создана:")
print(df.to_string())

# Создание JSON с конфигурацией приложения
app_config = {
    "title": "Smart Sheet - Система управления производственными данными",
    "data_source": "production_data.csv",
    "features": {
        "data_management": {
            "add_record": True,
            "edit_record": True,
            "delete_record": True,
            "bulk_operations": True
        },
        "analytics": {
            "weight_charts": True,
            "color_distribution": True,
            "section_comparison": True,
            "container_stats": True
        },
        "task_management": {
            "task_tracking": True,
            "progress_monitoring": True,
            "notifications": True,
            "deadline_alerts": True
        },
        "export_import": {
            "csv_export": True,
            "excel_export": True,
            "json_export": True,
            "backup_restore": True
        }
    }
}

with open('app_config.json', 'w', encoding='utf-8') as f:
    json.dump(app_config, f, ensure_ascii=False, indent=2)

print("\nКонфигурация приложения сохранена в app_config.json")