"""
Модуль обработки JOIN операций между DataFrame
Оптимизирован для больших объемов данных
"""

import pandas as pd
import logging
from typing import Dict, List, Any
import gc

logger = logging.getLogger(__name__)


class JoinProcessor:
    """Обработчик JOIN операций"""

    def __init__(self, max_memory_gb: float = 4.0):
        """
        Инициализация процессора

        Args:
            max_memory_gb: Максимальный объем памяти (ГБ)
        """
        self.max_memory_gb = max_memory_gb

    def process_joins(self, dataframes: Dict[str, pd.DataFrame],
                     joins_config: List[Dict[str, Any]]) -> Dict[str, pd.DataFrame]:
        """
        Обрабатывает все JOIN операции

        Args:
            dataframes: Словарь алиас -> DataFrame
            joins_config: Конфигурация JOIN операций

        Returns:
            Обновленный словарь DataFrame с результатами JOIN
        """
        if not joins_config:
            logger.info("JOIN операции не заданы")
            return dataframes

        result_dfs = dataframes.copy()

        for i, join_config in enumerate(joins_config):
            logger.info(f"Обрабатываю JOIN #{i+1}")

            try:
                # Выполняем JOIN
                result_df = self._execute_join(result_dfs, join_config)

                # Определяем целевой файл для сохранения результата
                left_file = join_config['left']['file']
                result_dfs[left_file] = result_df

                logger.info(f"JOIN #{i+1} завершен. Результат: {len(result_df)} строк")

                # Очищаем память
                gc.collect()

            except Exception as e:
                logger.error(f"Ошибка в JOIN #{i+1}: {e}")
                raise

        return result_dfs

    def _execute_join(self, dataframes: Dict[str, pd.DataFrame],
                     join_config: Dict[str, Any]) -> pd.DataFrame:
        """
        Выполняет одну JOIN операцию

        Args:
            dataframes: Доступные DataFrame
            join_config: Конфигурация JOIN

        Returns:
            Результат JOIN
        """
        left_config = join_config['left']
        right_config = join_config['right']

        # Получаем DataFrame для левой и правой части
        left_df = self._get_join_dataframe(dataframes, left_config)
        right_df = self._get_join_dataframe(dataframes, right_config)

        # Определяем тип JOIN (по умолчанию LEFT)
        join_type = join_config.get('type', 'left').lower()

        # Выполняем JOIN
        left_key = left_config['column']
        right_key = right_config['column']

        logger.debug(f"JOIN {join_type}: {left_config['file']}.{left_key} = {right_config['file']}.{right_key}")

        # Проверяем существование колонок
        if left_key not in left_df.columns:
            raise ValueError(f"Колонка '{left_key}' не найдена в левой части JOIN")

        if right_key not in right_df.columns:
            raise ValueError(f"Колонка '{right_key}' не найдена в правой части JOIN")

        # Выполняем JOIN
        result = pd.merge(
            left_df,
            right_df,
            left_on=left_key,
            right_on=right_key,
            how=join_type,
            suffixes=('_left', '_right')
        )

        # Разрешаем конфликты колонок (если есть дубликаты)
        result = self._resolve_column_conflicts(result)

        return result

    def _get_join_dataframe(self, dataframes: Dict[str, pd.DataFrame],
                           side_config: Dict[str, Any]) -> pd.DataFrame:
        """
        Получает DataFrame для стороны JOIN

        Args:
            dataframes: Доступные DataFrame
            side_config: Конфигурация стороны

        Returns:
            DataFrame для JOIN
        """
        file_alias = side_config['file']
        sheet_name = side_config['sheet']

        if file_alias not in dataframes:
            raise ValueError(f"Файл '{file_alias}' не найден в данных")

        df = dataframes[file_alias]

        # Фильтруем по листу если нужно
        if '_sheet' in df.columns:
            df = df[df['_sheet'] == sheet_name].copy()

        return df

    def _execute_simple_join(self, dataframes: Dict[str, pd.DataFrame],
                           join_config: Dict[str, Any]) -> pd.DataFrame:
        """
        Выполняет простой JOIN в стиле install5.
        Формат: {left: "excel_1.11", right: "excel_2.1"}
        """
        left_ref = join_config["left"]  # "excel_1.11"
        right_ref = join_config["right"]  # "excel_2.1"

        # Парсим ссылки
        left_parts = left_ref.split(".")
        right_parts = right_ref.split(".")

        if len(left_parts) != 2 or len(right_parts) != 2:
            logger.error(f"Неверный формат JOIN: {left_ref} -> {right_ref}")
            return None

        left_file, left_col = left_parts
        right_file, right_col = right_parts

        # Преобразуем индексы колонок в числа (если нужно)
        try:
            left_col = int(left_col) - 1  # 1-based -> 0-based
            right_col = int(right_col) - 1
        except ValueError:
            # Уже строковые имена колонок
            pass

        if left_file not in dataframes or right_file not in dataframes:
            logger.error(f"Файл не найден в JOIN: {left_file} или {right_file}")
            return None

        left_df = dataframes[left_file]
        right_df = dataframes[right_file]

        logger.info(f"Выполняю простой JOIN: {left_file}.{left_col} LEFT JOIN {right_file}.{right_col}")

        # Выполняем LEFT JOIN
        merged_df = pd.merge(
            left_df,
            right_df,
            left_on=left_df.columns[left_col] if isinstance(left_col, int) else left_col,
            right_on=right_df.columns[right_col] if isinstance(right_col, int) else right_col,
            how="left",
            suffixes=('_left', '_right')
        )

        # Разрешаем конфликты колонок
        merged_df = self._resolve_column_conflicts(merged_df)

        return merged_df

    def _resolve_column_conflicts(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Разрешает конфликты имен колонок после JOIN

        Args:
            df: DataFrame с потенциальными конфликтами

        Returns:
            DataFrame с разрешенными конфликтами
        """
        # Находим колонки с суффиксами
        left_cols = [col for col in df.columns if col.endswith('_left')]
        right_cols = [col for col in df.columns if col.endswith('_right')]

        # Для каждой пары конфликтующих колонок
        for left_col in left_cols:
            base_name = left_col[:-5]  # Убираем '_left'
            right_col = base_name + '_right'

            if right_col in df.columns:
                # Если значения совпадают, оставляем одну колонку
                if df[left_col].equals(df[right_col]):
                    df = df.drop(columns=[right_col])
                    df = df.rename(columns={left_col: base_name})
                else:
                    # Иначе оставляем обе с суффиксами
                    pass

        return df