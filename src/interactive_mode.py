"""
Интерактивный режим работы программы
"""

import os
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
import pandas as pd
from rich.console import Console
from rich.table import Table
from rich.prompt import Prompt, Confirm
from rich.panel import Panel
from rich.text import Text

logger = logging.getLogger(__name__)


class InteractiveMode:
    """Интерактивный интерфейс"""

    def __init__(self):
        self.console = Console()

    def run_interactive(self, base_path: Path) -> Dict[str, Any]:
        """
        Запускает интерактивный режим

        Args:
            base_path: Базовый путь проекта

        Returns:
            Словарь с выбранными настройками
        """
        self.console.print(Panel.fit(
            "[bold blue]Excel to Word Generator[/bold blue]\n"
            "[dim]Интерактивный режим[/dim]",
            title="Добро пожаловать"
        ))

        settings = {}

        # Выбор конфигурации
        config_path = self._select_config_file(base_path)
        if not config_path:
            return {}

        settings['config_path'] = config_path

        # Выбор шаблона
        template_path = self._select_template_file(base_path)
        if not template_path:
            return {}

        settings['template_path'] = template_path

        # Выбор выходной директории
        output_dir = self._select_output_dir(base_path)
        settings['output_dir'] = output_dir

        return settings

    def _select_config_file(self, base_path: Path) -> Optional[str]:
        """
        Выбор конфигурационного файла

        Args:
            base_path: Базовый путь

        Returns:
            Путь к выбранному файлу или None
        """
        config_dir = base_path / "configs"

        if not config_dir.exists():
            # Создаем директорию configs и копируем демо-конфиг
            config_dir.mkdir(parents=True, exist_ok=True)
            demo_config = base_path / "demo" / "config.yaml"
            if demo_config.exists():
                import shutil
                shutil.copy2(demo_config, config_dir / "config.yaml")
                self.console.print("[green]Создана директория configs с демо-конфигурацией[/green]")
            else:
                self.console.print("[red]Директория configs не найдена и демо-конфиг отсутствует![/red]")
                return None
        else:
            # Проверяем, есть ли файлы в configs
            config_files = []
            for ext in ['*.json', '*.yaml', '*.yml']:
                config_files.extend(config_dir.glob(ext))
            if not config_files:
                # Если configs существует но пустая, копируем демо-конфиг
                demo_config = base_path / "demo" / "config.yaml"
                if demo_config.exists():
                    import shutil
                    shutil.copy2(demo_config, config_dir / "config.yaml")
                    self.console.print("[green]Добавлена демо-конфигурация в директорию configs[/green]")
                else:
                    self.console.print("[red]Директория configs пуста и демо-конфиг отсутствует![/red]")
                    return None

        # Ищем конфигурационные файлы
        config_files = []
        for ext in ['*.json', '*.yaml', '*.yml']:
            config_files.extend(config_dir.glob(ext))

        if not config_files:
            self.console.print("[red]Конфигурационные файлы не найдены![/red]")
            return None

        # Отображаем таблицу файлов
        table = Table(title="Доступные конфигурации")
        table.add_column("№", style="cyan", no_wrap=True)
        table.add_column("Файл", style="green")
        table.add_column("Тип", style="green")

        for i, config_file in enumerate(config_files, 1):
            file_type = config_file.suffix[1:].upper()
            table.add_row(str(i), config_file.name, file_type)

        self.console.print(table)

        # Выбор файла
        while True:
            choice = Prompt.ask(
                f"Выберите конфигурацию (1-{len(config_files)}) или 'q' для выхода",
                default="1"
            )

            if choice.lower() == 'q':
                return None

            try:
                index = int(choice) - 1
                if 0 <= index < len(config_files):
                    selected_file = config_files[index]
                    self.console.print(f"[green]Выбрана конфигурация: {selected_file.name}[/green]")
                    return str(selected_file)
                else:
                    self.console.print("[red]Неверный номер![/red]")
            except ValueError:
                self.console.print("[red]Введите число![/red]")

    def _select_template_file(self, base_path: Path) -> Optional[str]:
        """
        Выбор шаблона Word

        Args:
            base_path: Базовый путь

        Returns:
            Путь к выбранному шаблону или None
        """
        template_dir = base_path / "templates"

        if not template_dir.exists():
            self.console.print("[red]Директория templates не найдена![/red]")
            return None

        # Ищем шаблоны
        template_files = list(template_dir.glob("*.docx"))

        if not template_files:
            self.console.print("[red]Шаблоны Word не найдены![/red]")
            return None

        # Отображаем таблицу шаблонов
        table = Table(title="Доступные шаблоны")
        table.add_column("№", style="cyan", no_wrap=True)
        table.add_column("Шаблон", style="green")

        for i, template_file in enumerate(template_files, 1):
            table.add_row(str(i), template_file.name)

        self.console.print(table)

        # Выбор шаблона
        while True:
            choice = Prompt.ask(
                f"Выберите шаблон (1-{len(template_files)}) или 'q' для выхода",
                default="1"
            )

            if choice.lower() == 'q':
                return None

            try:
                index = int(choice) - 1
                if 0 <= index < len(template_files):
                    selected_file = template_files[index]
                    self.console.print(f"[green]Выбран шаблон: {selected_file.name}[/green]")
                    return str(selected_file)
                else:
                    self.console.print("[red]Неверный номер![/red]")
            except ValueError:
                self.console.print("[red]Введите число![/red]")

    def _select_output_dir(self, base_path: Path) -> str:
        """
        Выбор выходной директории

        Args:
            base_path: Базовый путь

        Returns:
            Путь к выходной директории
        """
        default_output = base_path / "output"

        # Предлагаем создать поддиректорию с текущей датой
        from datetime import datetime
        date_dir = default_output / datetime.now().strftime("%Y%m%d_%H%M%S")

        output_path = str(date_dir)

        if Confirm.ask(f"Использовать директорию: {output_path}?", default=True):
            return output_path
        else:
            custom_path = Prompt.ask("Введите путь к выходной директории", default=str(default_output))
            return custom_path

    def show_data_preview(self, dataframes: Dict[str, pd.DataFrame]):
        """
        Отображает превью данных

        Args:
            dataframes: Словарь алиас -> DataFrame
        """
        for alias, df in dataframes.items():
            self.console.print(f"\n[bold]Превью данных: {alias}[/bold]")

            if df.empty:
                self.console.print("[dim]Нет данных[/dim]")
                continue

            # Создаем таблицу
            table = Table()
            table.add_column("№", style="cyan", no_wrap=True)

            # Добавляем колонки (не больше 10)
            columns = [col for col in df.columns if col != '_sheet'][:10]
            for col in columns:
                table.add_column(col, style="white")

            # Добавляем данные (не больше 5 строк)
            for i, (_, row) in enumerate(df.head(5).iterrows()):
                values = [str(row[col])[:50] for col in columns]  # Ограничиваем длину
                table.add_row(str(i+1), *values)

            self.console.print(table)

            if len(df) > 5:
                self.console.print(f"[dim]... и ещё {len(df)-5} строк[/dim]")

    def show_progress(self, current: int, total: int, message: str = "Обработка"):
        """
        Отображает прогресс

        Args:
            current: Текущий шаг
            total: Общее количество
            message: Сообщение прогресса
        """
        from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        ) as progress:
            task = progress.add_task(f"{message}...", total=total)
            progress.update(task, completed=current)

    def show_success(self, message: str):
        """
        Отображает сообщение об успехе

        Args:
            message: Сообщение
        """
        self.console.print(f"[green]✓ {message}[/green]")

    def show_error(self, message: str):
        """
        Отображает сообщение об ошибке

        Args:
            message: Сообщение
        """
        self.console.print(f"[red]✗ {message}[/red]")

    def show_warning(self, message: str):
        """
        Отображает предупреждение

        Args:
            message: Предупреждение
        """
        self.console.print(f"[yellow]⚠ {message}[/yellow]")