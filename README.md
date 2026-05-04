# Excel to Word Generator

Программа для автоматической генерации Word-документов на основе данных из Excel-файлов с поддержкой JOIN операций.

## Возможности

- **Чтение Excel-файлов**: Поддержка больших файлов с chunked чтением
- **JOIN операции**: Объединение данных из нескольких Excel-файлов
- **Генерация Word-документов**: Создание документов по шаблонам с закладками
- **Интерактивный режим**: Удобный интерфейс для выбора настроек
- **Отчеты**: Автоматическая генерация отчетов о выполненной работе
- **Конфигурация**: Гибкая настройка через JSON/YAML файлы

## 📦 Установка

### 🔄 Из исходного кода

```bash
git clone <repository-url>
cd excel_word_generator
pip install -r requirements.txt
```

### 📦 Из wheel-пакетов (оффлайн)

```bash
# Установка из подготовленных wheel-пакетов
pip install --no-index --find-links=wheels -r requirements.txt
```

### 🐳 Docker (опционально)

```bash
# Сборка образа
docker build -t excel-word-generator .

# Запуск контейнера
docker run -v $(pwd):/app excel-word-generator
```

## ⚡ Быстрый старт

### 🚀 Автоматический режим (рекомендуется)

Программа автоматически найдет файлы и запустится:

```bash
python main.py
```

**Что ищется автоматически:**
- `config.yaml`, `config.yml`, `config.json`
- `demo/config.yaml` (демо-конфигурация)
- `advanced_config.yaml` (продвинутая конфигурация)
- Шаблоны в `templates/` и `demo/`
- Данные в директории конфигурации

### 🎯 Интерактивный режим

```bash
python main.py --interactive
```

### 💻 Командная строка

```bash
# Базовый запуск
python main.py --config config.yaml --template template.docx --output output/

# С автообнаружением
python main.py --config auto --template auto --output output/

# Без интерактивного режима
python main.py --config config.yaml --no-interactive
```

## 📁 Структура проекта

```
excel_word_generator/
├── 📄 main.py                    # Главная точка входа
├── 📋 requirements.txt           # Зависимости Python
├── 📦 wheels/                    # Wheel-пакеты для оффлайн установки
├── 🔧 src/                       # Исходный код
│   ├── __init__.py
│   ├── config_loader.py          # Загрузчик и валидатор конфигураций
│   ├── excel_reader.py           # Читатель Excel-файлов с chunked чтением
│   ├── join_processor.py         # Обработчик JOIN операций
│   ├── word_generator.py         # Генератор Word-документов
│   ├── data_transformer.py       # Трансформации данных
│   ├── utils.py                  # Утилиты для работы с данными
│   ├── interactive_mode.py       # Интерактивный интерфейс
│   └── report_generator.py       # Генератор отчетов
├── ⚙️ configs/                   # Примеры конфигураций
├── 📄 templates/                 # Шаблоны Word-документов
├── 📊 demo/                      # Демо-файлы и примеры
│   ├── config.yaml              # Базовая демо-конфигурация
│   ├── advanced_config.yaml     # Продвинутая конфигурация
│   ├── data.xlsx                # Тестовые данные
│   └── output/                  # Выходные файлы демо
├── 🧪 tests/                    # Модульные тесты
└── 📦 install/                  # Скрипты установки
```

## ⚙️ Конфигурация

### 📋 Базовая конфигурация (YAML)

```yaml
# Основной источник данных
master: employees

# Источники данных
sources:
  employees:
    path: "data/employees.xlsx"
    sheet: "Employees"
  departments:
    path: "data/departments.xlsx"
    sheet: "Departments"

# JOIN операции (простой синтаксис)
links:
  - left: "employees.department_id"
    right: "departments.id"

# Путь к шаблону
template_path: "templates/employee_card.docx"
```

### 🔧 Продвинутая конфигурация с переменными

```yaml
# Переменные для переиспользования
variables:
  base_path: "demo"
  output_dir: "{{variables.base_path}}/output"
  template_dir: "templates"

# Источники данных с переменными
sources:
  employees:
    path: "{{variables.base_path}}/data.xlsx"
    sheet: "Employees"
  departments:
    path: "{{variables.base_path}}/data.xlsx"
    sheet: "Departments"

# Трансформации данных
transformations:
  full_name:
    source: "first_name"
    type: "string"
    upper: true
    trim: true

  phone_formatted:
    source: "phone"
    type: "phone"
    mask: "+7 (***) ***-**-**"

  salary_formatted:
    source: "salary"
    type: "number"
    decimal_places: 2
    thousands_separator: " "

# JOIN операции
links:
  - left: "employees.1"    # employees.id
    right: "departments.1" # departments.id

# Настройки генерации
output:
  filename_pattern: "{{full_name}} - {{current_date}}.docx"
  folder_pattern: "{{variables.output_dir}}/{{department_name}}"

# Путь к шаблону с переменными
template_path: "{{variables.template_dir}}/employee_template.docx"
```

### 📄 JSON конфигурация (расширенная)

```json
{
  "variables": {
    "base_path": "demo",
    "template_dir": "templates"
  },
  "sources": {
    "employees": {
      "path": "{{variables.base_path}}/data.xlsx",
      "sheet": "Employees"
    }
  },
  "transformations": {
    "full_name": {
      "source": "first_name",
      "type": "string",
      "upper": true
    }
  },
  "links": [
    {"left": "employees.1", "right": "departments.1"}
  ],
  "template_path": "{{variables.template_dir}}/template.docx",
  "output": {
    "filename_pattern": "{{full_name}}.docx"
  }
}
```

### 🔗 JOIN более 2 таблиц

Можно объединять данные из трёх и более Excel-файлов, указывая несколько JOIN подряд:

```yaml
sources:
  employees:
    path: "data/employees.xlsx"
    sheet: 0
  departments:
    path: "data/departments.xlsx"
    sheet: 0
  positions:
    path: "data/positions.xlsx"
    sheet: 0

joins:
  - left: employees.3      # department_id
    right: departments.1   # id
  - left: employees.4      # position_id
    right: positions.1     # id
```

Результат: данные `employees` последовательно обогащаются колонками из `departments`, затем из `positions`.

### 🎯 Гибкий source в трансформациях

В `field_transformations` поле `source` поддерживает два формата:

**1. Прямой ключ (обратная совместимость):**
```yaml
folder_id:
  source: "4"
  type: regnum
  mask: "***-***-******"
```

**2. Точечная нотация `файл.колонка`:**
```yaml
folder_id:
  source: excel_1.4      # 4-я колонка из файла excel_1
  type: regnum
  mask: "***-***-******"
  auto_pad_left: true
  pad_to_length: 12
  pad_char: "0"
```

Точечная нотация автоматически учитывает суффиксы `_left` / `_right`, которые появляются после JOIN. Это позволяет явно указывать источник данных для трансформации.

### 🎭 Настраиваемые маски

Поле `mask` в трансформациях задаёт шаблон форматирования. Символ `*` заменяется очередным символом значения, остальные символы остаются как есть.

**Примеры масок:**

| Маска | Значение | Результат |
|-------|----------|-----------|
| `***-***-******` | `4001036343` | `004-001-036343` |
| `+7 (***) ***-**-**` | `9161234567` | `+7 (916) 123-45-67` |
| `***-***-*** **` | `12345678901` | `123-456-789 01` |
| `**** **** **** ****` | `4276123456781234` | `4276 1234 5678 1234` |

```yaml
field_transformations:
  phone_formatted:
    source: excel_1.5
    type: phone
    mask: "+7 (***) ***-**-**"

  snils_formatted:
    source: excel_1.6
    type: snils
    mask: "***-***-*** **"

  card_formatted:
    source: excel_2.3
    type: regnum
    mask: "**** **** **** ****"
```

**💡 Примечания:**
- Русскоязычные названия файлов и ключей полностью поддерживаются
- Переменные расширяются автоматически: `{{variables.name}}`
- Каждый алиас соответствует ровно одному листу Excel-файла

## 📄 Шаблоны Word

В шаблонах Word используйте закладки с расширенными плейсхолдерами:

### 🎯 Базовые плейсхолдеры

#### Формат по имени столбца
`{alias_column}` - где column - имя столбца из Excel

- `{employees_name}` - имя сотрудника из файла employees
- `{departments_title}` - название отдела из файла departments

#### Формат по номеру столбца (рекомендуется)
`{alias_number}` - где number - номер столбца начиная с 1

- `{employees_1}` - первый столбец из файла employees
- `{employees_2}` - второй столбец из файла employees

### 🔧 Расширенные плейсхолдеры

#### Переменные конфигурации
- `{{variables.company_name}}` - переменная из конфигурации
- `{{variables.base_path}}` - путь из переменных

#### Трансформации данных
- `{{full_name}}` - результат трансформации full_name
- `{{phone_formatted}}` - отформатированный телефон
- `{{salary_formatted}}` - зарплата с разделителями

#### Специальные плейсхолдеры
- `{{current_date}}` - текущая дата
- `{{row_number}}` - номер строки в данных

### 📋 Примеры использования в шаблоне:

```
Уважаемый {{full_name}}!

Ваш табельный номер: {{employees_1}}
Телефон: {{phone_formatted}}
Зарплата: {{salary_formatted}} руб.

Дата: {{current_date}}
Компания: {{variables.company_name}}
```

## Формирование имен файлов и папок

Программа поддерживает гибкое формирование имен файлов и структуры папок через конфигурацию:

### Параметры output

- `filename_pattern` - шаблон имени файла
- `folder_pattern` - шаблон структуры папок
- `field_mappings` - маппинг полей для подстановки

### Поддерживаемые маски

- `***-***-******` - подставляет значение поля (например, для СНИЛС: 123-456-789012)
- `DD.MM.YYYY` - текущая дата в формате день.месяц.год
- Произвольные ключи из `field_mappings`

### Примеры

```json
"output": {
  "filename_pattern": "***-***-****** уведомление.docx",
  "folder_pattern": "DD.MM.YYYY/***-***-******",
  "field_mappings": {
    "snils": "snils_field",
    "reg_number": "registration_number"
  }
}
```

Результат:
```
25.12.2024/
├── 123-456-789012/
│   ├── 123-456-789012 уведомление.docx
│   └── 987-654-321098 уведомление.docx
└── 111-222-333444/
    └── 111-222-333444 уведомление.docx
```

## Примеры использования

### 1. Простая генерация

```bash
# Интерактивный режим
python main.py

# С указанием файлов
python main.py --config configs/example.json --template templates/contract.docx --output output/
```

### 2. Генерация с JOIN

```bash
python main.py --config configs/join_example.json --template templates/report.docx --output reports/
```

### 3. Без интерактивного режима

```bash
python main.py --config configs/batch.json --template templates/batch.docx --output batch_output/ --no-interactive
```

### 4. Короткий синтаксис

```bash
python excel_word_generator/main.py --config config.json --template template.docx --output output/
```

### 5. С использованием номеров столбцов в шаблонах

```bash
python excel_word_generator/main.py --config config.json --template template_with_numbers.docx --output output/
```

## 🔧 Требования

### Системные требования
- **Python**: 3.8 или выше
- **Операционная система**: Windows, Linux, macOS

### Зависимости Python
- **pandas** - обработка данных Excel
- **openpyxl** - чтение Excel-файлов
- **python-docx** - генерация Word-документов
- **PyYAML** - поддержка YAML конфигураций
- **rich** - красивый консольный интерфейс

### Рекомендуемые ресурсы
- **RAM**: Минимум 2GB, рекомендуется 4GB+
- **Диск**: 100MB свободного места
- **Процессор**: Современный CPU для обработки больших файлов

## 📋 Changelog

### v2.0.0 (Текущая версия)
- ✅ **Новые возможности:**
  - Переменные конфигурации (`variables`)
  - Трансформации данных (`transformations`)
  - Расширенные плейсхолдеры с переменными
  - Автообнаружение файлов и шаблонов
  - Простой синтаксис JOIN операций
  - Поддержка русских названий файлов

- ✅ **Улучшения:**
  - Умный поиск конфигураций и шаблонов
  - Расширенная система плейсхолдеров
  - Лучшая обработка ошибок
  - Модульные тесты для новых функций

### v1.0.0
- Базовая функциональность генерации Word из Excel
- JOIN операции
- Интерактивный режим
- JSON/YAML конфигурации

## 📞 Поддержка

- 📧 **Email**: Создавайте issues в репозитории проекта
- 📖 **Документация**: Подробные примеры в папке `demo/`
- 🐛 **Баги**: Описывайте проблемы с примерами конфигураций

## 📄 Лицензия

MIT License - свободное использование и модификация.

---

**🚀 Готовы начать?** Просто запустите `python main.py` и программа автоматически найдет все нужные файлы!
