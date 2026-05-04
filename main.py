#!/usr/bin/env python3
"""
Главная точка входа программы Excel to Word Generator
"""

import sys
import logging
import time
from pathlib import Path
from typing import Dict, Any, Optional, List
import pandas as pd

# Импорты модулей
from src.config_loader import ConfigLoader, ConfigValidationError
from src.excel_reader import ExcelReader
from src.join_processor import JoinProcessor
from src.word_generator import WordGenerator
from src.report_generator import ReportGenerator
from src.interactive_mode import InteractiveMode

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('excel_word_generator.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


class ExcelWordGenerator:
    """Основной класс программы"""

    def __init__(self):
        self.config_loader = ConfigLoader()
        self.excel_reader = ExcelReader()
        self.join_processor = JoinProcessor()
        self.word_generator = WordGenerator()
        self.report_generator = ReportGenerator()
        self.interactive_mode = InteractiveMode()

    def run(self, config_path: Optional[str] = None,
            template_path: Optional[str] = None,
            output_dir: Optional[str] = None,
            interactive: bool = True) -> int:
        """
        Запуск программы

        Args:
            config_path: Путь к конфигурационному файлу
            template_path: Путь к шаблону Word
            output_dir: Выходная директория
            interactive: Использовать интерактивный режим

        Returns:
            Код выхода (0 - успех, 1 - ошибка)
        """
        try:
            logger.info("Запуск Excel to Word Generator")

            # Определяем настройки
            settings = self._get_settings(config_path, template_path, output_dir, interactive)
            if not settings:
                return 1

            # Загружаем конфигурацию
            config = self._load_config(settings['config_path'])

            # Читаем Excel-файлы
            dataframes = self._read_excel_files(config)

            # Показываем превью данных в интерактивном режиме
            if interactive:
                self.interactive_mode.show_data_preview(dataframes)

                if not self.interactive_mode.Confirm.ask("Продолжить генерацию?", default=True):
                    logger.info("Генерация отменена пользователем")
                    return 0

            # Обрабатываем JOIN
            dataframes = self._process_joins(dataframes, config)

            # Генерируем Word-документы
            generated_files = self._generate_documents(dataframes, config, settings)

            # Генерируем отчет
            processing_stats = self._collect_stats(config, dataframes, generated_files)
            report_path = self.report_generator.generate_report(
                config, dataframes, generated_files, settings['output_dir'], processing_stats
            )

            # Выводим результаты
            self._show_results(generated_files, report_path)

            logger.info("Генерация завершена успешно")
            return 0

        except Exception as e:
            logger.error(f"Критическая ошибка: {e}")
            if interactive:
                self.interactive_mode.show_error(str(e))
            return 1

    def _get_settings(self, config_path: Optional[str], template_path: Optional[str],
                     output_dir: Optional[str], interactive: bool) -> Optional[Dict[str, str]]:
        """
        Получает настройки для работы

        Args:
            config_path: Путь к конфигу
            template_path: Путь к шаблону
            output_dir: Выходная директория
            interactive: Интерактивный режим

        Returns:
            Словарь настроек или None
        """
        if interactive and not all([config_path, template_path, output_dir]):
            # Интерактивный режим
            base_path = Path(__file__).parent
            settings = self.interactive_mode.run_interactive(base_path)
            return settings
        else:
            # Автообнаружение конфигурации
            if not config_path:
                config_path = self._auto_discover_config()

            # Проверяем обязательные параметры
            if not config_path:
                logger.error("Не указан путь к конфигурационному файлу и не удалось автообнаружить")
                return None

            discovered_output_dir = None

            # Загружаем конфигурацию для получения template_path
            try:
                temp_config = self.config_loader.load_config(config_path)
                temp_config = self._resolve_paths(temp_config, Path(config_path).parent.resolve())

                # Автообнаружение шаблона из конфигурации
                if not template_path:
                    template_path = temp_config.get("template_path")
                    if template_path:
                        logger.info(f"Шаблон из конфигурации: {template_path}")

                # Автообнаружение выходной директории из конфигурации
                if not output_dir:
                    output_base_dir = temp_config.get("output_base_dir")
                    if output_base_dir:
                        discovered_output_dir = output_base_dir
                        logger.info(f"Выходная директория из конфигурации: {discovered_output_dir}")

            except Exception as e:
                logger.warning(f"Не удалось загрузить конфигурацию для автообнаружения: {e}")

            if not template_path:
                logger.error("Не указан путь к шаблону Word и не удалось автообнаружить")
                return None

            if not output_dir:
                output_dir = discovered_output_dir if discovered_output_dir else "output"

            return {
                'config_path': config_path,
                'template_path': template_path,
                'output_dir': output_dir
            }

    def _auto_discover_config(self) -> Optional[str]:
        """Автоматически обнаруживает конфигурационный файл."""
        candidates = [
            "config.yaml", "config.yml", "config.json",
            "demo/config.yaml", "demo/config.yml", "demo/config.json",
            "advanced_config.yaml", "advanced_config.yml"
        ]

        for candidate in candidates:
            if Path(candidate).exists():
                logger.info(f"Автообнаружен конфигурационный файл: {candidate}")
                return candidate

        return None

    def _expand_template_path(self, template_path: str, variables: Dict[str, Any]) -> str:
        """Расширяет переменные в пути к шаблону."""
        if not variables:
            return template_path

        expanded = template_path
        for var_name, var_value in variables.items():
            expanded = expanded.replace(f"{{{{variables.{var_name}}}}}", str(var_value))

        return expanded

    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """
        Загружает и валидирует конфигурацию

        Args:
            config_path: Путь к конфигурационному файлу

        Returns:
            Загруженная конфигурация
        """
        logger.info(f"Загружаю конфигурацию: {config_path}")

        try:
            config = self.config_loader.load_config(config_path)

            # Преобразуем относительные пути в абсолютные относительно директории конфига
            config_dir = Path(config_path).parent.resolve()
            config = self._resolve_paths(config, config_dir)

            logger.info("Конфигурация загружена и валидирована")
            return config
        except (ConfigValidationError, FileNotFoundError) as e:
            raise RuntimeError(f"Ошибка загрузки конфигурации: {e}")

    def _resolve_paths(self, config: Dict[str, Any], config_dir: Path) -> Dict[str, Any]:
        """
        Преобразует относительные пути в абсолютные относительно директории конфига
        """
        # Пути в files
        files = config.get('files', {})
        for alias, file_cfg in files.items():
            path = file_cfg.get('path', '')
            if path and not Path(path).is_absolute():
                file_cfg['path'] = str((config_dir / path).resolve())

        # Путь к шаблону
        template_path = config.get('template_path', '')
        if template_path and not Path(template_path).is_absolute():
            config['template_path'] = str((config_dir / template_path).resolve())

        # Выходная директория
        output_base_dir = config.get('output_base_dir', '')
        if output_base_dir and not Path(output_base_dir).is_absolute():
            config['output_base_dir'] = str((config_dir / output_base_dir).resolve())

        return config

    def _read_excel_files(self, config: Dict[str, Any]) -> Dict[str, pd.DataFrame]:
        """
        Читает Excel-файлы

        Args:
            config: Конфигурация

        Returns:
            Словарь алиас -> DataFrame
        """
        logger.info("Читаю Excel-файлы")

        start_time = time.time()
        dataframes = self.excel_reader.read_excel_files(config)

        # Валидируем данные
        warnings = self.excel_reader.validate_data(dataframes, config)
        for warning in warnings:
            logger.warning(warning)

        elapsed = time.time() - start_time
        logger.info(f"Excel-файлы прочитаны за {elapsed:.2f} сек")

        return dataframes

    def _process_joins(self, dataframes: Dict[str, pd.DataFrame],
                      config: Dict[str, Any]) -> Dict[str, pd.DataFrame]:
        """
        Обрабатывает JOIN операции

        Args:
            dataframes: Исходные DataFrame
            config: Конфигурация

        Returns:
            Обработанные DataFrame
        """
        joins = config.get('joins', [])
        if not joins:
            logger.info("JOIN операции не требуются")
            return dataframes

        logger.info(f"Обрабатываю {len(joins)} JOIN операций")

        start_time = time.time()
        result_dfs = self.join_processor.process_joins(dataframes, joins)

        elapsed = time.time() - start_time
        logger.info(f"JOIN операции выполнены за {elapsed:.2f} сек")

        return result_dfs

    def _generate_documents(self, dataframes: Dict[str, pd.DataFrame],
                           config: Dict[str, Any], settings: Dict[str, str]) -> List[str]:
        """
        Генерирует Word-документы

        Args:
            dataframes: Данные
            config: Конфигурация
            settings: Настройки

        Returns:
            Список созданных файлов
        """
        master_alias = config['master']
        template_path = settings['template_path']
        output_dir = settings['output_dir']

        if master_alias not in dataframes:
            raise RuntimeError(f"Мастер-файл '{master_alias}' не найден в данных")

        master_df = dataframes[master_alias]

        if master_df.empty:
            raise RuntimeError(f"Мастер-файл '{master_alias}' пустой")

        logger.info(f"Генерирую документы по шаблону: {template_path}")
        logger.info(f"Количество документов: {len(master_df)}")

        start_time = time.time()

        # Конвертируем DataFrame в список словарей для генератора
        data_rows = master_df.to_dict('records')

        generated_files = self.word_generator.generate_documents(
            template_path, data_rows, output_dir, master_alias, config
        )

        elapsed = time.time() - start_time
        logger.info(f"Документы сгенерированы за {elapsed:.2f} сек")

        return generated_files

    def _collect_stats(self, config: Dict[str, Any], dataframes: Dict[str, pd.DataFrame],
                      generated_files: List[str]) -> Dict[str, Any]:
        """
        Собирает статистику обработки

        Args:
            config: Конфигурация
            dataframes: Данные
            generated_files: Созданные файлы

        Returns:
            Статистика
        """
        return {
            'total_time': 0,  # Будет заполнено выше
            'performance': {
                'files_processed': len(dataframes),
                'documents_generated': len(generated_files),
                'total_rows': sum(len(df) for df in dataframes.values())
            },
            'errors': [],
            'warnings': [],
            'logs': []
        }

    def _show_results(self, generated_files: List[str], report_path: str):
        """
        Отображает результаты работы

        Args:
            generated_files: Созданные файлы
            report_path: Путь к отчету
        """
        print("\n" + "="*50)
        print("ГЕНЕРАЦИЯ ЗАВЕРШЕНА")
        print("="*50)
        print(f"Создано документов: {len(generated_files)}")
        print(f"Отчет: {report_path}")

        if generated_files:
            print("\nСозданные файлы:")
            for i, file_path in enumerate(generated_files[:5], 1):
                print(f"  {i}. {Path(file_path).name}")

            if len(generated_files) > 5:
                print(f"  ... и ещё {len(generated_files) - 5} файлов")

        print("\nСпасибо за использование Excel to Word Generator!")


def main():
    """Главная функция"""
    import argparse

    parser = argparse.ArgumentParser(description='Excel to Word Generator')
    parser.add_argument('--config', help='Путь к конфигурационному файлу')
    parser.add_argument('--template', help='Путь к шаблону Word')
    parser.add_argument('--output', help='Выходная директория')
    parser.add_argument('--interactive', action='store_true',
                       help='Включить интерактивный режим')
    parser.add_argument('--no-interactive', action='store_true',
                       help='Отключить интерактивный режим')

    args = parser.parse_args()

    # Определяем интерактивный режим
    interactive = not args.no_interactive

    # Создаем и запускаем генератор
    generator = ExcelWordGenerator()
    exit_code = generator.run(
        config_path=args.config,
        template_path=args.template,
        output_dir=args.output,
        interactive=interactive
    )

    sys.exit(exit_code)


if __name__ == '__main__':
    main()