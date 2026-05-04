"""
Модуль генерации отчетов о выполненной работе
"""

import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List
import pandas as pd
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Генератор отчетов"""

    def __init__(self):
        self.date_format = "%d.%m.%Y %H:%M:%S"

    def generate_report(self, config: Dict[str, Any], dataframes: Dict[str, pd.DataFrame],
                       generated_files: List[str], output_dir: str,
                       processing_stats: Dict[str, Any]) -> str:
        """
        Генерирует отчет о выполненной работе

        Args:
            config: Конфигурация
            dataframes: Обработанные данные
            generated_files: Список созданных файлов
            output_dir: Выходная директория
            processing_stats: Статистика обработки

        Returns:
            Путь к созданному отчету
        """
        report_path = Path(output_dir) / f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"

        doc = Document()
        doc.add_heading('Отчет о генерации документов', 0)

        # Общая информация
        self._add_general_info(doc, config, processing_stats)

        # Статистика данных
        self._add_data_stats(doc, dataframes)

        # Статистика генерации
        self._add_generation_stats(doc, generated_files, processing_stats)

        # Детали обработки
        self._add_processing_details(doc, processing_stats)

        # Сохраняем отчет
        doc.save(report_path)
        logger.info(f"Отчет сохранен: {report_path}")

        return str(report_path)

    def _add_general_info(self, doc: Document, config: Dict[str, Any],
                         processing_stats: Dict[str, Any]):
        """
        Добавляет общую информацию в отчет

        Args:
            doc: Документ
            config: Конфигурация
            processing_stats: Статистика
        """
        doc.add_heading('Общая информация', level=1)

        info_table = doc.add_table(rows=1, cols=2)
        info_table.style = 'Table Grid'

        # Заголовки
        hdr_cells = info_table.rows[0].cells
        hdr_cells[0].text = 'Параметр'
        hdr_cells[1].text = 'Значение'

        # Данные
        rows_data = [
            ('Дата генерации', datetime.now().strftime(self.date_format)),
            ('Мастер-файл', config.get('master', 'N/A')),
            ('Количество файлов', len(config.get('files', {}))),
            ('Количество JOIN операций', len(config.get('joins', []))),
            ('Время обработки', f"{processing_stats.get('total_time', 0):.2f} сек"),
        ]

        for param, value in rows_data:
            row_cells = info_table.add_row().cells
            row_cells[0].text = param
            row_cells[1].text = str(value)

        doc.add_paragraph()

    def _add_data_stats(self, doc: Document, dataframes: Dict[str, pd.DataFrame]):
        """
        Добавляет статистику данных

        Args:
            doc: Документ
            dataframes: DataFrame'ы
        """
        doc.add_heading('Статистика данных', level=1)

        if not dataframes:
            doc.add_paragraph('Данные не найдены')
            return

        stats_table = doc.add_table(rows=1, cols=4)
        stats_table.style = 'Table Grid'

        # Заголовки
        hdr_cells = stats_table.rows[0].cells
        hdr_cells[0].text = 'Файл'
        hdr_cells[1].text = 'Строк'
        hdr_cells[2].text = 'Колонок'
        hdr_cells[3].text = 'Размер (MB)'

        total_rows = 0
        total_size = 0

        for alias, df in dataframes.items():
            row_cells = stats_table.add_row().cells
            row_cells[0].text = alias
            row_cells[1].text = str(len(df))
            row_cells[2].text = str(len(df.columns))

            # Оцениваем размер
            size_mb = df.memory_usage(deep=True).sum() / (1024**2)
            row_cells[3].text = f"{size_mb:.2f}"

            total_rows += len(df)
            total_size += size_mb

        # Итого
        total_cells = stats_table.add_row().cells
        total_cells[0].text = 'Итого'
        total_cells[0].paragraphs[0].runs[0].font.bold = True
        total_cells[1].text = str(total_rows)
        total_cells[2].text = '-'
        total_cells[3].text = f"{total_size:.2f}"

        doc.add_paragraph()

    def _add_generation_stats(self, doc: Document, generated_files: List[str],
                             processing_stats: Dict[str, Any]):
        """
        Добавляет статистику генерации

        Args:
            doc: Документ
            generated_files: Созданные файлы
            processing_stats: Статистика
        """
        doc.add_heading('Статистика генерации', level=1)

        doc.add_paragraph(f'Создано документов: {len(generated_files)}')

        if generated_files:
            doc.add_paragraph('Созданные файлы:')
            for file_path in generated_files[:10]:  # Показываем первые 10
                doc.add_paragraph(f'• {Path(file_path).name}', style='List Bullet')

            if len(generated_files) > 10:
                doc.add_paragraph(f'... и ещё {len(generated_files) - 10} файлов')

        # Производительность
        perf_stats = processing_stats.get('performance', {})
        if perf_stats:
            doc.add_paragraph()
            doc.add_paragraph('Производительность:')
            for key, value in perf_stats.items():
                if isinstance(value, float):
                    doc.add_paragraph(f'• {key}: {value:.2f}', style='List Bullet')
                else:
                    doc.add_paragraph(f'• {key}: {value}', style='List Bullet')

        doc.add_paragraph()

    def _add_processing_details(self, doc: Document, processing_stats: Dict[str, Any]):
        """
        Добавляет детали обработки

        Args:
            doc: Документ
            processing_stats: Статистика
        """
        doc.add_heading('Детали обработки', level=1)

        # Ошибки и предупреждения
        errors = processing_stats.get('errors', [])
        warnings = processing_stats.get('warnings', [])

        if errors:
            doc.add_heading('Ошибки', level=2)
            for error in errors:
                p = doc.add_paragraph(error, style='List Bullet')
                p.runs[0].font.color.rgb = RGBColor(255, 0, 0)  # Красный

        if warnings:
            doc.add_heading('Предупреждения', level=2)
            for warning in warnings:
                p = doc.add_paragraph(warning, style='List Bullet')
                p.runs[0].font.color.rgb = RGBColor(255, 165, 0)  # Оранжевый

        # Логи обработки
        logs = processing_stats.get('logs', [])
        if logs:
            doc.add_heading('Лог обработки', level=2)
            for log_entry in logs[-20:]:  # Последние 20 записей
                doc.add_paragraph(log_entry, style='List Bullet')

        # Завершающая информация
        doc.add_paragraph()
        doc.add_paragraph('Отчет сгенерирован автоматически программой Excel to Word Generator',
                         style='Intense Quote')