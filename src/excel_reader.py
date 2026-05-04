"""
Модуль чтения Excel-файлов с поддержкой алиасов и больших файлов
"""

import pandas as pd
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
import warnings

logger = logging.getLogger(__name__)


class ExcelReader:
    """Читатель Excel-файлов"""

    def __init__(self, chunk_size: int = 50000, max_memory_gb: float = 4.0):
        """
        Инициализация читателя

        Args:
            chunk_size: Размер чанка для больших файлов
            max_memory_gb: Максимальный объем памяти (ГБ)
        """
        self.chunk_size = chunk_size
        self.max_memory_gb = max_memory_gb

    def read_excel_files(self, config: Dict[str, Any]) -> Dict[str, pd.DataFrame]:
        """
        Читает все Excel-файлы из конфигурации

        Args:
            config: Конфигурация с описанием файлов

        Returns:
            Словарь алиас -> DataFrame
        """
        dataframes = {}

        files_config = config.get('files', {})

        for alias, file_config in files_config.items():
            logger.info(f"Читаю файл '{alias}': {file_config['path']}")

            try:
                df = self._read_single_file(file_config)
                dataframes[alias] = df

                logger.info(f"Файл '{alias}' прочитан: {len(df)} строк, {len(df.columns)} колонок")

            except Exception as e:
                logger.error(f"Ошибка чтения файла '{alias}': {e}")
                raise

        return dataframes

    def _read_single_file(self, file_config: Dict[str, Any]) -> pd.DataFrame:
        """
        Читает один Excel-файл

        Args:
            file_config: Конфигурация файла

        Returns:
            DataFrame с данными
        """
        file_path = Path(file_config['path'])
        sheets = file_config['sheets']

        if not file_path.exists():
            raise FileNotFoundError(f"Файл не найден: {file_path}")

        # Определяем размер файла
        file_size_mb = file_path.stat().st_size / (1024**2)

        if file_size_mb > 100:  # Файл больше 100MB
            logger.info(f"Большой файл ({file_size_mb:.1f}MB), использую chunked чтение")
            return self._read_large_file(file_path, sheets)
        else:
            return self._read_normal_file(file_path, sheets)

    def _read_normal_file(self, file_path: Path, sheets: List[str]) -> pd.DataFrame:
        """
        Читает обычный Excel-файл

        Args:
            file_path: Путь к файлу
            sheets: Список листов для чтения

        Returns:
            DataFrame с данными
        """
        all_data = []

        for sheet_name in sheets:
            try:
                # Читаем лист
                df = pd.read_excel(
                    file_path,
                    sheet_name=sheet_name,
                    engine='openpyxl',
                    dtype=str  # Читаем все как строки для безопасности
                )

                # Добавляем колонку с именем листа
                df['_sheet'] = sheet_name

                all_data.append(df)
                logger.debug(f"Лист '{sheet_name}' прочитан: {len(df)} строк")

            except Exception as e:
                logger.error(f"Ошибка чтения листа '{sheet_name}': {e}")
                raise

        # Объединяем все листы
        if not all_data:
            raise ValueError("Не удалось прочитать ни один лист")

        result_df = pd.concat(all_data, ignore_index=True, sort=False)

        # Очищаем данные
        result_df = self._clean_dataframe(result_df)

        return result_df

    def _read_large_file(self, file_path: Path, sheets: List[str]) -> pd.DataFrame:
        """
        Читает большой Excel-файл по чанкам

        Args:
            file_path: Путь к файлу
            sheets: Список листов для чтения

        Returns:
            DataFrame с данными
        """
        all_data = []

        for sheet_name in sheets:
            try:
                logger.info(f"Читаю большой лист '{sheet_name}' по чанкам")

                # Читаем по чанкам
                chunk_iter = pd.read_excel(
                    file_path,
                    sheet_name=sheet_name,
                    engine='openpyxl',
                    chunksize=self.chunk_size,
                    dtype=str
                )

                sheet_data = []
                for chunk in chunk_iter:
                    # Очищаем чанк
                    chunk = self._clean_dataframe(chunk)
                    chunk['_sheet'] = sheet_name
                    sheet_data.append(chunk)

                if sheet_data:
                    sheet_df = pd.concat(sheet_data, ignore_index=True, sort=False)
                    all_data.append(sheet_df)
                    logger.info(f"Лист '{sheet_name}' прочитан: {len(sheet_df)} строк")

            except Exception as e:
                logger.error(f"Ошибка чтения большого листа '{sheet_name}': {e}")
                raise

        # Объединяем все листы
        if not all_data:
            raise ValueError("Не удалось прочитать ни один лист")

        result_df = pd.concat(all_data, ignore_index=True, sort=False)

        return result_df

    def _clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Очищает DataFrame от пустых строк и колонок

        Args:
            df: Исходный DataFrame

        Returns:
            Очищенный DataFrame
        """
        # Переименовываем колонки в 1-based числа для удобства
        df.columns = [str(i + 1) for i in range(len(df.columns))]

        # Удаляем полностью пустые строки
        df = df.dropna(how='all')

        # Не удаляем пустые колонки, чтобы нумерация соответствовала Excel

        # Сбрасываем индекс
        df = df.reset_index(drop=True)

        # Очищаем строковые значения
        for col in df.select_dtypes(include=['object']):
            df[col] = df[col].astype(str).str.strip()

        return df

    def validate_data(self, dataframes: Dict[str, pd.DataFrame],
                     config: Dict[str, Any]) -> List[str]:
        """
        Валидирует прочитанные данные

        Args:
            dataframes: Прочитанные DataFrame
            config: Конфигурация

        Returns:
            Список предупреждений
        """
        warnings_list = []

        files_config = config.get('files', {})

        for alias, df in dataframes.items():
            file_config = files_config[alias]

            # Проверяем наличие данных
            if df.empty:
                warnings_list.append(f"Файл '{alias}' пустой")

            # Проверяем обязательные колонки для JOIN
            joins = config.get('joins', [])
            for join in joins:
                for side in ['left', 'right']:
                    if join[side]['file'] == alias:
                        column = join[side]['column']
                        if column not in df.columns:
                            warnings_list.append(
                                f"Колонка '{column}' не найдена в файле '{alias}' для JOIN"
                            )

        return warnings_list