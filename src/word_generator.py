"""
Модуль генерации Word-документов по шаблонам
Поддерживает .docx (через python-docx) и .rtf (через текстовый replace)
"""

import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Tuple
from docx import Document
import re
import copy

logger = logging.getLogger(__name__)


class WordGenerator:
    """Генератор Word-документов"""

    def __init__(self):
        self.date_format = "%d.%m.%Y"

    def generate_documents(self, template_path: str, data_rows: List[Dict[str, Any]],
                           output_dir: str, master_alias: str,
                           config: Dict[str, Any] = None) -> List[str]:
        """
        Генерирует документы по шаблону
        """
        template_path = Path(template_path)
        output_dir = Path(output_dir)

        if not template_path.exists():
            raise FileNotFoundError(f"Шаблон не найден: {template_path}")

        output_dir.mkdir(parents=True, exist_ok=True)

        current_date = datetime.now().strftime(self.date_format)

        # Извлекаем настройки из конфига
        variables = config.get("variables", {}) if config else {}
        transformations = config.get("field_transformations", {}) if config else {}
        output_config = config.get("file_naming", {}) if config else {}
        replace_rules = config.get("replace_rules", {}) if config else {}

        created_files = []

        for i, row in enumerate(data_rows):
            try:
                # Применяем трансформации
                transformed_data = self._apply_transformations(row, transformations)

                # Генерируем имя файла и путь
                filename, relative_path = self._generate_filename_and_path(
                    row, transformed_data, master_alias, i, output_config, variables, current_date
                )
                full_output_path = output_dir / relative_path
                full_output_path.parent.mkdir(parents=True, exist_ok=True)

                # Генерируем документ
                if template_path.suffix.lower() == '.rtf':
                    self._generate_rtf_document(
                        template_path, row, transformed_data, full_output_path,
                        master_alias, variables, current_date, replace_rules
                    )
                else:
                    self._generate_docx_document(
                        template_path, row, transformed_data, full_output_path,
                        master_alias, variables, current_date, replace_rules
                    )

                created_files.append(str(full_output_path))
                logger.info(f"Создан документ: {filename}")

            except Exception as e:
                logger.error(f"Ошибка генерации документа #{i+1}: {e}")
                raise

        return created_files

    def _generate_docx_document(self, template_path: Path, row: Dict[str, Any],
                                transformed_data: Dict[str, Any], output_path: Path,
                                master_alias: str, variables: Dict[str, Any],
                                current_date: str, replace_rules: Dict[str, str]):
        """Генерирует .docx документ"""
        doc = Document(template_path)

        # Подготавливаем данные для замены
        replacements = self._build_replacements(
            row, transformed_data, master_alias, variables, current_date, replace_rules
        )

        # Заменяем во всех параграфах
        for paragraph in doc.paragraphs:
            self._replace_in_paragraph(paragraph, replacements)

        # Заменяем в таблицах
        for table in doc.tables:
            for row_obj in table.rows:
                for cell in row_obj.cells:
                    for paragraph in cell.paragraphs:
                        self._replace_in_paragraph(paragraph, replacements)

        doc.save(output_path)

    def _generate_rtf_document(self, template_path: Path, row: Dict[str, Any],
                               transformed_data: Dict[str, Any], output_path: Path,
                               master_alias: str, variables: Dict[str, Any],
                               current_date: str, replace_rules: Dict[str, str]):
        """Генерирует .rtf документ через текстовый replace"""
        with open(template_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()

        replacements = self._build_replacements(
            row, transformed_data, master_alias, variables, current_date, replace_rules
        )

        for placeholder, value in replacements.items():
            content = content.replace(str(placeholder), str(value))

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)

    def _build_replacements(self, row: Dict[str, Any], transformed_data: Dict[str, Any],
                            master_alias: str, variables: Dict[str, Any],
                            current_date: str, replace_rules: Dict[str, str]) -> Dict[str, str]:
        """Строит словарь замен"""
        replacements = {}

        # Замены из replace_rules конфига
        for placeholder_template, source_ref in replace_rules.items():
            value = self._resolve_value(source_ref, row, transformed_data, master_alias, variables, current_date)
            replacements[placeholder_template] = value

        # Стандартные плейсхолдеры
        for key, value in row.items():
            replacements[f"{{{{excel_1_{key}}}}}"] = str(value) if value is not None else ""
            replacements[f"{{{key}}}"] = str(value) if value is not None else ""

        # Трансформированные данные
        for key, value in transformed_data.items():
            replacements[f"{{{{{key}}}}}"] = str(value) if value is not None else ""

        # Переменные
        for key, value in variables.items():
            replacements[f"{{{{variables.{key}}}}}"] = str(value) if value is not None else ""

        # Текущая дата
        replacements["{{TODAY}}"] = current_date
        replacements["{{current_date}}"] = current_date

        return replacements

    def _resolve_value(self, source_ref: Any, row: Dict[str, Any],
                       transformed_data: Dict[str, Any], master_alias: str,
                       variables: Dict[str, Any], current_date: str) -> str:
        """Разрешает значение по ссылке"""
        if source_ref == "current_date":
            return current_date

        if isinstance(source_ref, str):
            # Проверяем трансформации
            if source_ref in transformed_data:
                val = transformed_data[source_ref]
                return str(val) if val is not None else ""

            # Проверяем переменные
            if source_ref in variables:
                val = variables[source_ref]
                return str(val) if val is not None else ""

            # Поддержка точечной нотации: excel_1.2, excel_2.2 и т.д.
            if '.' in source_ref:
                parts = source_ref.split('.')
                if len(parts) == 2:
                    file_alias, col = parts

                    # Пробуем различные варианты имен колонок после JOIN
                    candidates = [col]

                    # Если это мастер-файл, пробуем с суффиксом _left
                    if file_alias == master_alias:
                        candidates.append(f"{col}_left")
                    else:
                        # Для joined файлов пробуем _right
                        candidates.append(f"{col}_right")

                    for candidate in candidates:
                        if candidate in row:
                            val = row[candidate]
                            return str(val) if val is not None else ""

                    # Не нашли - возвращаем пустую строку
                    return ""

            # Проверяем row (включая составные ключи после JOIN)
            if source_ref in row:
                val = row[source_ref]
                return str(val) if val is not None else ""

        return str(source_ref) if source_ref is not None else ""

    def _replace_in_paragraph(self, paragraph, replacements: Dict[str, str]):
        """Заменяет текст в параграфе, сохраняя форматирование"""
        # Собираем полный текст параграфа
        full_text = ''.join(run.text for run in paragraph.runs)

        # Нормализуем дублирующиеся фигурные скобки
        # (Word может разбить placeholder на несколько run'ов, порождая {{{{...}}}})
        full_text = full_text.replace('{{{{', '{{').replace('}}}}', '}}')

        # Применяем замены
        modified = False
        for placeholder, value in replacements.items():
            if placeholder in full_text:
                full_text = full_text.replace(placeholder, str(value))
                modified = True

        if not modified:
            return

        # Распределяем текст обратно по run'ам
        if len(paragraph.runs) == 1:
            paragraph.runs[0].text = full_text
            return

        # Для множественных run'ов: заменяем в первом, очищаем остальные
        if paragraph.runs:
            paragraph.runs[0].text = full_text
            for run in paragraph.runs[1:]:
                run.text = ""

    def _generate_filename_and_path(self, row: Dict[str, Any], transformed_data: Dict[str, Any],
                                    master_alias: str, index: int, output_config: Dict[str, Any],
                                    variables: Dict[str, Any], current_date: str) -> Tuple[str, str]:
        """Генерирует имя файла и относительный путь"""
        if not output_config:
            filename = self._generate_default_filename(row, master_alias, index)
            return filename, filename

        filename_pattern = output_config.get('file_mask') or output_config.get('filename_pattern')
        folder_pattern = output_config.get('folder_mask') or output_config.get('folder_pattern')

        if filename_pattern:
            filename = self._apply_pattern(
                filename_pattern, row, transformed_data, variables, current_date
            )
        else:
            filename = self._generate_default_filename(row, master_alias, index)

        if folder_pattern:
            folder_path = self._apply_pattern(
                folder_pattern, row, transformed_data, variables, current_date
            )
            relative_path = str(Path(folder_path) / filename)
        else:
            relative_path = filename

        return filename, relative_path

    def _apply_pattern(self, pattern: str, row: Dict[str, Any], transformed_data: Dict[str, Any],
                       variables: Dict[str, Any], current_date: str) -> str:
        """Применяет шаблон с подстановкой значений"""
        result = pattern

        # Плейсхолдеры трансформаций
        for key, value in transformed_data.items():
            result = result.replace(f"{{{{{key}}}}}", str(value) if value is not None else "")

        # Плейсхолдеры переменных
        for key, value in variables.items():
            result = result.replace(f"{{{{variables.{key}}}}}", str(value) if value is not None else "")

        # Плейсхолдеры данных
        for key, value in row.items():
            result = result.replace(f"{{{{{key}}}}}", str(value) if value is not None else "")

        # Специальные плейсхолдеры
        result = result.replace("{{TODAY}}", current_date)
        result = result.replace("{{TEKDAT}}", current_date)
        result = result.replace("{{current_date}}", current_date)

        # Очистка недопустимых символов
        result = re.sub(r'[\x3c\x3e\x3a\x22\x2f\x5c\x7c\x3f\x2a]', '_', result)

        return result

    def _generate_default_filename(self, row: Dict[str, Any], master_alias: str, index: int) -> str:
        """Генерирует стандартное имя файла"""
        preferred_fields = ['id', 'name', 'title', 'фамилия', 'имя']
        parts = []

        for field in preferred_fields:
            if field in row and row[field]:
                parts.append(str(row[field]).replace(' ', '_'))
                break

        if not parts:
            parts.append(f"document_{index+1}")

        date_str = datetime.now().strftime("%Y%m%d")
        parts.append(date_str)

        filename = "_".join(parts) + ".docx"
        return re.sub(r'[\x3c\x3e\x3a\x22\x2f\x5c\x7c\x3f\x2a]', '_', filename)

    def _apply_transformations(self, row: Dict[str, Any],
                               transformations_cfg: Dict[str, Any]) -> Dict[str, Any]:
        """Применяет трансформации к строке данных"""
        if not transformations_cfg:
            return {}

        try:
            from src.data_transformer import DataTransformer
            transformer = DataTransformer()
            return transformer.apply_transformations(row, transformations_cfg)
        except Exception as e:
            logger.warning(f"Не удалось применить трансформации: {e}")
            return {}
