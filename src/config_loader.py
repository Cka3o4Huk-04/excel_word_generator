"""
Модуль загрузки и валидации конфигурационных файлов
Поддерживает JSON и YAML форматы
"""

import json
import yaml
import os
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime


class ConfigValidationError(Exception):
    """Ошибка валидации конфигурации"""
    def __init__(self, message: str, field: Optional[str] = None):
        super().__init__(message)
        self.message = message
        self.field = field


class ConfigLoader:
    """Загрузчик конфигурационных файлов"""

    SUPPORTED_FORMATS = ['.json', '.yaml', '.yml']

    def __init__(self, base_path: Optional[Path] = None):
        self.base_path = base_path or Path.cwd()

    def load_config(self, config_path: str) -> Dict[str, Any]:
        """
        Загружает конфигурацию из файла

        Args:
            config_path: Путь к конфигурационному файлу

        Returns:
            Словарь с конфигурацией

        Raises:
            ConfigValidationError: При ошибках валидации
            FileNotFoundError: Если файл не найден
        """
        config_file = Path(config_path)

        # Проверяем существование файла
        if not config_file.exists():
            raise FileNotFoundError(f"Конфигурационный файл не найден: {config_path}")

        # Определяем формат по расширению
        if config_file.suffix.lower() not in self.SUPPORTED_FORMATS:
            raise ConfigValidationError(
                f"Неподдерживаемый формат файла. Поддерживаются: {', '.join(self.SUPPORTED_FORMATS)}"
            )

        # Загружаем файл
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                if config_file.suffix.lower() == '.json':
                    config = json.load(f)
                else:  # yaml/yml
                    config = yaml.safe_load(f)
        except (json.JSONDecodeError, yaml.YAMLError) as e:
            raise ConfigValidationError(f"Ошибка парсинга файла: {e}")

        # Нормализуем конфигурацию (поддержка альтернативных форматов)
        config = self._normalize_config(config)

        # Валидируем конфигурацию
        self._validate_config(config, config_file.parent)

        return config

    def _normalize_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Нормализует конфигурацию из альтернативных форматов в стандартный формат
        """
        if not config:
            return config

        # Раскрываем переменные в путях до нормализации
        variables = config.get('variables', {})

        # Поддержка sources вместо files
        if 'sources' in config and 'files' not in config:
            config['files'] = {}
            for alias, source_cfg in config['sources'].items():
                file_cfg = dict(source_cfg)
                file_cfg['alias'] = alias
                # sheet -> sheets
                if 'sheet' in file_cfg and 'sheets' not in file_cfg:
                    file_cfg['sheets'] = [file_cfg.pop('sheet')]
                # Раскрываем переменные в path
                if 'path' in file_cfg:
                    file_cfg['path'] = self._expand_variables(file_cfg['path'], variables)
                config['files'][alias] = file_cfg

        # Раскрываем переменные в template_path
        if 'template_path' in config:
            config['template_path'] = self._expand_variables(config['template_path'], variables)

        # Раскрываем переменные в output_base_dir
        if 'output_base_dir' in config:
            config['output_base_dir'] = self._expand_variables(config['output_base_dir'], variables)

        # Нормализуем joins из простого формата (excel_1.11) в структурированный
        joins = config.get('joins', [])
        for join in joins:
            for side in ['left', 'right']:
                if isinstance(join.get(side), str):
                    ref = join[side]
                    parts = ref.split('.')
                    if len(parts) == 2:
                        file_alias, col = parts
                        # Оставляем колонку как строку (1-based число)
                        # Определяем sheet из конфига файла
                        default_sheet = 0
                        files = config.get('files', {})
                        if file_alias in files:
                            file_info = files[file_alias]
                            if 'sheets' in file_info and file_info['sheets']:
                                default_sheet = file_info['sheets'][0]
                            elif 'sheet' in file_info:
                                default_sheet = file_info['sheet']
                        join[side] = {
                            'file': file_alias,
                            'sheet': default_sheet,
                            'column': col
                        }

        # field_transformations -> transformations
        if 'field_transformations' in config and 'transformations' not in config:
            config['transformations'] = config['field_transformations']

        # file_naming -> output
        if 'file_naming' in config and 'output' not in config:
            config['output'] = config['file_naming']

        # Автоматически добавляем tekdat в variables из current_date
        current_date_cfg = config.get('current_date', {})
        if current_date_cfg.get('enabled', False):
            date_format = "%d.%m.%Y"
            fmt = current_date_cfg.get('format', '')
            if fmt:
                # Раскрываем переменные в формате (например, {{variables.date_format}})
                fmt = self._expand_variables(fmt, config.get('variables', {}))
                # Убираем оставшиеся фигурные скобки если есть
                fmt = fmt.replace('{{', '').replace('}}', '')
                if fmt:
                    date_format = fmt
            tekdat_value = datetime.now().strftime(date_format)
            if 'variables' not in config:
                config['variables'] = {}
            config['variables']['tekdat'] = tekdat_value

        return config

    def _validate_config(self, config: Dict[str, Any], config_dir: Path):
        """
        Валидирует структуру конфигурации

        Args:
            config: Загруженная конфигурация
            config_dir: Директория конфигурационного файла

        Raises:
            ConfigValidationError: При ошибках валидации
        """
        # Проверяем обязательные поля
        required_fields = ['master', 'files']
        for field in required_fields:
            if field not in config:
                raise ConfigValidationError(f"Отсутствует обязательное поле: {field}", field)

        # Проверяем master
        master = config['master']
        if master not in config['files']:
            raise ConfigValidationError(f"Master файл '{master}' не найден в списке files", 'master')

        # Проверяем files
        files = config.get('files', {})
        if not isinstance(files, dict):
            raise ConfigValidationError("Поле 'files' должно быть объектом", 'files')

        for alias, file_config in files.items():
            self._validate_file_config(alias, file_config, config_dir)

        # Проверяем joins (опционально)
        joins = config.get('joins', [])
        if joins:
            self._validate_joins(joins, config['files'])

        # Проверяем output (опционально)
        output = config.get('output', {})
        if output:
            self._validate_output_config(output)

    def _validate_file_config(self, alias: str, file_config: Dict[str, Any], config_dir: Path):
        """
        Валидирует конфигурацию отдельного файла

        Args:
            alias: Алиас файла
            file_config: Конфигурация файла
            config_dir: Директория конфигурационного файла
        """
        required_file_fields = ['path', 'alias', 'sheets']

        for field in required_file_fields:
            if field not in file_config:
                raise ConfigValidationError(
                    f"Отсутствует обязательное поле '{field}' для файла '{alias}'",
                    f"files.{alias}.{field}"
                )

        # Проверяем алиас
        if file_config['alias'] != alias:
            raise ConfigValidationError(
                f"Алиас '{file_config['alias']}' не соответствует ключу '{alias}'",
                f"files.{alias}.alias"
            )

        # Проверяем существование файла
        file_path = config_dir / file_config['path']
        if not file_path.exists():
            raise ConfigValidationError(
                f"Файл не найден: {file_path}",
                f"files.{alias}.path"
            )

        # Проверяем sheets
        sheets = file_config['sheets']
        if not isinstance(sheets, list) or not sheets:
            raise ConfigValidationError(
                f"Поле 'sheets' должно быть непустым массивом для файла '{alias}'",
                f"files.{alias}.sheets"
            )

    def _validate_joins(self, joins: list, files: Dict[str, Any]):
        """
        Валидирует конфигурацию JOIN операций

        Args:
            joins: Список JOIN конфигураций
            files: Конфигурация файлов
        """
        for i, join in enumerate(joins):
            required_join_fields = ['left', 'right']

            for field in required_join_fields:
                if field not in join:
                    raise ConfigValidationError(
                        f"Отсутствует обязательное поле '{field}' в join #{i}",
                        f"joins[{i}].{field}"
                    )

            # Проверяем left и right
            for side in ['left', 'right']:
                side_config = join[side]
                required_side_fields = ['file', 'sheet', 'column']

                for field in required_side_fields:
                    if field not in side_config:
                        raise ConfigValidationError(
                            f"Отсутствует обязательное поле '{field}' в join #{i} ({side})",
                            f"joins[{i}].{side}.{field}"
                        )

                # Проверяем существование файла
                file_alias = side_config['file']
                if file_alias not in files:
                    raise ConfigValidationError(
                        f"Файл '{file_alias}' не найден в конфигурации для join #{i} ({side})",
                        f"joins[{i}].{side}.file"
                    )

                # Проверяем лист
                sheet_name = side_config['sheet']
                if sheet_name not in files[file_alias]['sheets']:
                    raise ConfigValidationError(
                        f"Лист '{sheet_name}' не найден в файле '{file_alias}' для join #{i} ({side})",
                        f"joins[{i}].{side}.sheet"
                    )

    def _validate_output_config(self, output: Dict[str, Any]):
        """
        Валидирует конфигурацию выходных файлов

        Args:
            output: Конфигурация output
        """
        # Проверяем filename_pattern (опционально)
        filename_pattern = output.get('filename_pattern')
        if filename_pattern and not isinstance(filename_pattern, str):
            raise ConfigValidationError(
                "Поле 'filename_pattern' должно быть строкой",
                'output.filename_pattern'
            )

        # Проверяем folder_pattern (опционально)
        folder_pattern = output.get('folder_pattern')
        if folder_pattern and not isinstance(folder_pattern, str):
            raise ConfigValidationError(
                "Поле 'folder_pattern' должно быть строкой",
                'output.folder_pattern'
            )

        # Проверяем field_mappings (опционально)
        field_mappings = output.get('field_mappings', {})
        if field_mappings and not isinstance(field_mappings, dict):
            raise ConfigValidationError(
                "Поле 'field_mappings' должно быть объектом",
                'output.field_mappings'
            )

        # Проверяем что все значения в field_mappings - строки
        for key, value in field_mappings.items():
            if not isinstance(value, str):
                raise ConfigValidationError(
                    f"Значение '{key}' в field_mappings должно быть строкой",
                    f'output.field_mappings.{key}'
                )

    def _expand_variables(self, text: str, variables: Dict[str, Any]) -> str:
        """
        Раскрывает переменные в тексте

        Args:
            text: Исходный текст с плейсхолдерами
            variables: Словарь переменных

        Returns:
            Текст с раскрытыми переменными
        """
        if not text or not variables:
            return text

        result = text
        for var_name, var_value in variables.items():
            placeholder = f"{{{{variables.{var_name}}}}}"
            result = result.replace(placeholder, str(var_value))

        return result
