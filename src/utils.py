"""
Утилиты для работы с данными и текстом
"""

import re
from typing import Dict, Any, Optional


def resolve_placeholders(text: str, row_data: Dict[str, Any],
                        current_date: str = None,
                        transformations: Dict[str, Any] = None,
                        variables: Dict[str, Any] = None) -> str:
    """
    Разрешает плейсхолдеры в тексте

    Args:
        text: Исходный текст с плейсхолдерами
        row_data: Данные строки
        current_date: Текущая дата
        transformations: Трансформации данных
        variables: Переменные конфигурации

    Returns:
        Текст с разрешенными плейсхолдерами
    """
    if not text:
        return ""

    result = text

    # Разрешаем переменные конфигурации
    if variables:
        for var_name, var_value in variables.items():
            placeholder = f"{{{{variables.{var_name}}}}}"
            result = result.replace(placeholder, str(var_value))

    # Разрешаем трансформации
    if transformations:
        for trans_name, trans_value in transformations.items():
            placeholder = f"{{{{{trans_name}}}}}"
            result = result.replace(placeholder, str(trans_value))

    # Разрешаем данные строки
    for key, value in row_data.items():
        placeholder = f"{{{key}}}"
        result = result.replace(placeholder, str(value) if value is not None else "")

    # Разрешаем специальные плейсхолдеры
    if current_date:
        result = result.replace("{{current_date}}", current_date)

    return result


def apply_mask(value: Any, mask: str) -> str:
    """
    Применяет маску к значению

    Args:
        value: Значение для маскирования
        mask: Маска (например, "+7 (***) ***-**-**")

    Returns:
        Замаскированное значение
    """
    if value is None or value == "":
        return ""

    value_str = str(value)
    result = ""
    value_index = 0

    for char in mask:
        if char == "*" and value_index < len(value_str):
            result += value_str[value_index]
            value_index += 1
        else:
            result += char

    return result


def safe_filename(filename: str) -> str:
    """
    Создает безопасное имя файла

    Args:
        filename: Исходное имя файла

    Returns:
        Безопасное имя файла
    """
    if not filename:
        return "unnamed"

    # Заменяем запрещенные символы
    safe_name = re.sub(r'[<>:"/\\|?*]', '_', filename)

    # Убираем лишние пробелы
    safe_name = safe_name.strip()

    # Если пустое, возвращаем дефолт
    if not safe_name:
        return "unnamed"

    return safe_name


def evaluate_filter(row: Dict[str, Any], filter_expr: str) -> bool:
    """
    Оценивает фильтр для строки данных

    Args:
        row: Данные строки
        filter_expr: Выражение фильтра

    Returns:
        True если строка проходит фильтр
    """
    if not filter_expr or not filter_expr.strip():
        return True

    try:
        # Простые фильтры
        filter_expr = filter_expr.strip()

        # Равенство
        if " == " in filter_expr:
            left, right = filter_expr.split(" == ", 1)
            left_val = _get_value_from_row(row, left.strip())
            right_val = _parse_value(right.strip())
            return left_val == right_val

        # Неравенство
        elif " != " in filter_expr:
            left, right = filter_expr.split(" != ", 1)
            left_val = _get_value_from_row(row, left.strip())
            right_val = _parse_value(right.strip())
            return left_val != right_val

        # Сравнения
        elif " > " in filter_expr:
            left, right = filter_expr.split(" > ", 1)
            left_val = _get_value_from_row(row, left.strip())
            right_val = _parse_value(right.strip())
            return left_val > right_val

        elif " >= " in filter_expr:
            left, right = filter_expr.split(" >= ", 1)
            left_val = _get_value_from_row(row, left.strip())
            right_val = _parse_value(right.strip())
            return left_val >= right_val

        elif " < " in filter_expr:
            left, right = filter_expr.split(" < ", 1)
            left_val = _get_value_from_row(row, left.strip())
            right_val = _parse_value(right.strip())
            return left_val < right_val

        elif " <= " in filter_expr:
            left, right = filter_expr.split(" <= ", 1)
            left_val = _get_value_from_row(row, left.strip())
            right_val = _parse_value(right.strip())
            return left_val <= right_val

        # Содержит
        elif " contains " in filter_expr:
            left, right = filter_expr.split(" contains ", 1)
            left_val = str(_get_value_from_row(row, left.strip())).lower()
            right_val = _parse_value(right.strip()).lower()
            return right_val in left_val

        # Начинается с
        elif " startswith " in filter_expr:
            left, right = filter_expr.split(" startswith ", 1)
            left_val = str(_get_value_from_row(row, left.strip()))
            right_val = _parse_value(right.strip())
            return left_val.startswith(right_val)

        # Заканчивается на
        elif " endswith " in filter_expr:
            left, right = filter_expr.split(" endswith ", 1)
            left_val = str(_get_value_from_row(row, left.strip()))
            right_val = _parse_value(right.strip())
            return left_val.endswith(right_val)

        # Если не распознали фильтр, пропускаем строку
        return True

    except Exception:
        # В случае ошибки фильтрации пропускаем строку
        return True


def _get_value_from_row(row: Dict[str, Any], key: str) -> Any:
    """Получает значение из строки по ключу"""
    return row.get(key)


def _parse_value(value_str: str) -> Any:
    """Парсит строковое значение в соответствующий тип"""
    value_str = value_str.strip()

    # Убираем кавычки
    if (value_str.startswith('"') and value_str.endswith('"')) or \
       (value_str.startswith("'") and value_str.endswith("'")):
        return value_str[1:-1]

    # Числа
    try:
        # Целое
        if '.' not in value_str:
            return int(value_str)
        # Дробное
        else:
            return float(value_str)
    except ValueError:
        pass

    # Булевы
    if value_str.lower() in ('true', 'false'):
        return value_str.lower() == 'true'

    # Строка
    return value_str


def expand_variables(text: str, variables: Dict[str, Any]) -> str:
    """
    Расширяет переменные в тексте

    Args:
        text: Исходный текст
        variables: Словарь переменных

    Returns:
        Текст с расширенными переменными
    """
    if not text or not variables:
        return text

    result = text
    for var_name, var_value in variables.items():
        placeholder = f"{{{{variables.{var_name}}}}}"
        result = result.replace(placeholder, str(var_value))

    return result