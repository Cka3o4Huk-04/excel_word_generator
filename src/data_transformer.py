"""
Модуль трансформации данных для Excel to Word Generator.
Реализует продвинутые трансформации полей по аналогии с install5.
"""

import math
import re
import logging
from datetime import datetime
from typing import Any, Dict, Optional

import numpy as np

from src.utils import apply_mask

logger = logging.getLogger(__name__)


class DataTransformer:
    """Трансформер данных с поддержкой масок и форматирования."""

    def __init__(self):
        pass

    def transform_field(
        self,
        value: Any,
        config: Dict[str, Any],
        nan_replacement: str = "",
    ) -> Any:
        """
        Применяет одну трансформацию к значению.
        """
        if value is None or (isinstance(value, float) and math.isnan(value)):
            value = nan_replacement

        trans_type = config.get("type", "string")

        # Дополнение нулями слева
        if config.get("auto_pad_left") and config.get("pad_to_length"):
            pad_len = int(config["pad_to_length"])
            pad_char = str(config.get("pad_char", "0"))
            s = str(value).strip()
            if len(s) < pad_len:
                s = pad_char * (pad_len - len(s)) + s
            value = s

        if trans_type == "string":
            s = str(value)
            if config.get("trim"):
                s = s.strip()
            if config.get("upper"):
                s = s.upper()
            if config.get("lower"):
                s = s.lower()
            if config.get("replace_newlines"):
                s = s.replace("\r\n", config["replace_newlines"]).replace("\n", config["replace_newlines"])
            return s

        if trans_type in ("snils", "phone", "regnum"):
            s = re.sub(r"\D", "", str(value))
            mask = config.get("mask")
            if mask:
                return apply_mask(s, mask)
            return s

        if trans_type == "number":
            try:
                num = float(value)
            except (ValueError, TypeError):
                logger.warning("Не удалось преобразовать '%s' в число", value)
                return nan_replacement
            decimal_places = config.get("decimal_places")
            if decimal_places is not None:
                num = round(num, int(decimal_places))
            result = str(num)
            if config.get("thousands_separator"):
                parts = result.split(".")
                int_part = parts[0]
                # Добавляем разделитель тысяч
                int_part = "{:,}".format(int(float(int_part))).replace(",", config["thousands_separator"])
                if len(parts) > 1:
                    result = f"{int_part}.{parts[1]}"
                else:
                    result = int_part
            return result

        if trans_type == "date":
            fmt = config.get("format", "%d.%m.%Y")
            if isinstance(value, datetime):
                return value.strftime(fmt)
            try:
                dt = datetime.strptime(str(value), config.get("input_format", "%Y-%m-%d"))
                return dt.strftime(fmt)
            except (ValueError, TypeError):
                logger.warning("Не удалось преобразовать '%s' в дату", value)
                return str(value)

        return str(value)

    def _resolve_source_value(
        self,
        row: Dict[str, Any],
        source_ref: str,
    ) -> Any:
        """
        Разрешает значение по ссылке source.

        Поддерживает:
        - Прямой ключ: "4" (ищет в row напрямую)
        - Точечная нотация: "excel_1.4" (ищет с учётом суффиксов _left/_right после JOIN)
        """
        if not source_ref:
            return None

        # Если нет точки — прямой ключ (обратная совместимость)
        if "." not in source_ref:
            return row.get(source_ref)

        # Парсим точечную нотацию: excel_1.4
        parts = source_ref.split(".")
        if len(parts) != 2:
            # Неизвестный формат — пробуем как прямой ключ
            return row.get(source_ref)

        file_alias, col = parts

        # Пробуем найти значение по очереди: col → col_left → col_right
        candidates = [col, f"{col}_left", f"{col}_right"]
        for candidate in candidates:
            if candidate in row:
                return row[candidate]

        # Ничего не нашли
        return None

    def apply_transformations(
        self,
        row: Dict[str, Any],
        transformations_cfg: Dict[str, Any],
        nan_replacement: str = "",
    ) -> Dict[str, Any]:
        """
        Применяет все трансформации к строке данных.
        Возвращает словарь {имя_трансформации: значение}.
        """
        result = {}
        for name, cfg in transformations_cfg.items():
            source_key = cfg.get("source")
            if not source_key:
                logger.warning("Трансформация '%s': отсутствует 'source'", name)
                result[name] = nan_replacement
                continue

            raw_value = self._resolve_source_value(row, source_key)
            try:
                result[name] = self.transform_field(raw_value, cfg, nan_replacement)
            except Exception as e:
                logger.error("Ошибка трансформации '%s' для source '%s': %s", name, source_key, e)
                result[name] = nan_replacement

        return result
