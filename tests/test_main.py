import unittest
import tempfile
import os
from pathlib import Path
from unittest.mock import patch, MagicMock
from main import ExcelWordGenerator


class TestExcelWordGenerator(unittest.TestCase):

    def setUp(self):
        self.generator = ExcelWordGenerator()

    def test_auto_discover_config(self):
        """Тст автообнаружения конфигурации."""
        # Создаем временный файл конфигурации
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("""
master: test
files:
  test:
    path: test.xlsx
    alias: test
    sheets: [main]
""")
            config_file = f.name

        try:
            # Меняем рабочую директорию на директорию файла
            original_cwd = os.getcwd()
            os.chdir(Path(config_file).parent)

            # Копируем файл в текущую директорию как config.yaml
            import shutil
            shutil.copy(config_file, 'config.yaml')

            result = self.generator._auto_discover_config()
            self.assertEqual(result, 'config.yaml')

        finally:
            os.chdir(original_cwd)
            os.unlink(config_file)
            if os.path.exists('config.yaml'):
                os.unlink('config.yaml')

    def test_auto_discover_config_not_found(self):
        """Тест автообнаружения когда файл не найден."""
        result = self.generator._auto_discover_config()
        self.assertIsNone(result)

    @patch('main.Path.exists')
    def test_expand_template_path(self, mock_exists):
        """Тест расширения пути к шаблону."""
        mock_exists.return_value = True

        variables = {
            'base_path': '/data',
            'template_dir': 'templates'
        }

        template_path = '{{variables.base_path}}/{{variables.template_dir}}/template.docx'
        result = self.generator._expand_template_path(template_path, variables)

        self.assertEqual(result, '/data/templates/template.docx')

    def test_expand_template_path_no_variables(self):
        """Тест расширения пути без переменных."""
        template_path = 'template.docx'
        result = self.generator._expand_template_path(template_path, {})

        self.assertEqual(result, 'template.docx')

    def test_get_settings_auto_discovery(self):
        """Тест получения настроек с автообнаружением."""
        # Создаем временную конфигурацию
        config_content = """
variables:
  base_path: demo
  template_dir: templates
template_path: "{{variables.template_dir}}/template.docx"
master: employees
sources:
  employees:
    path: "{{variables.base_path}}/data.xlsx"
    sheet: "Employees"
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(config_content)
            config_file = f.name

        try:
            # Меняем рабочую директорию
            original_cwd = os.getcwd()
            os.chdir(Path(config_file).parent)

            # Копируем как config.yaml
            import shutil
            shutil.copy(config_file, 'config.yaml')

            # Мокаем Path.exists для шаблона
            with patch('main.Path.exists') as mock_exists:
                mock_exists.return_value = True

                settings = self.generator._get_settings(None, None, None, False)

                self.assertIsNotNone(settings)
                self.assertEqual(settings['config_path'], 'config.yaml')
                self.assertEqual(settings['template_path'], 'templates/template.docx')
                self.assertEqual(settings['output_dir'], 'output')

        finally:
            os.chdir(original_cwd)
            os.unlink(config_file)
            if os.path.exists('config.yaml'):
                os.unlink('config.yaml')

    def test_get_settings_manual_params(self):
        """Тест получения настроек с ручными параметрами."""
        settings = self.generator._get_settings('config.yaml', 'template.docx', 'output_dir', False)

        self.assertEqual(settings['config_path'], 'config.yaml')
        self.assertEqual(settings['template_path'], 'template.docx')
        self.assertEqual(settings['output_dir'], 'output_dir')

    def test_get_settings_missing_required(self):
        """Тест получения настроек с отсутствующими обязательными параметрами."""
        settings = self.generator._get_settings(None, None, None, False)
        self.assertIsNone(settings)

    @patch('main.ExcelWordGenerator._load_config')
    @patch('main.ExcelWordGenerator._read_excel_files')
    @patch('main.ExcelWordGenerator._process_joins')
    @patch('main.ExcelWordGenerator._generate_documents')
    @patch('main.ExcelWordGenerator._collect_stats')
    @patch('main.ReportGenerator.generate_report')
    @patch('main.ExcelWordGenerator._show_results')
    def test_run_success(self, mock_show_results, mock_generate_report, mock_collect_stats,
                         mock_generate_docs, mock_process_joins, mock_read_files, mock_load_config):
        """Тест успешного выполнения run."""
        # Настройка моков
        mock_load_config.return_value = {'master': 'test'}
        mock_read_files.return_value = {'test': MagicMock()}
        mock_process_joins.return_value = {'test': MagicMock()}
        mock_generate_docs.return_value = ['output/file1.docx']
        mock_collect_stats.return_value = {}
        mock_generate_report.return_value = 'report.html'

        # Создаем временную конфигурацию
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('master: test\nfiles: {}')
            config_file = f.name

        try:
            exit_code = self.generator.run(config_path=config_file, interactive=False)
            self.assertEqual(exit_code, 0)

        finally:
            os.unlink(config_file)

    @patch('main.ExcelWordGenerator._get_settings')
    def test_run_settings_error(self, mock_get_settings):
        """Тест run с ошибкой получения настроек."""
        mock_get_settings.return_value = None

        exit_code = self.generator.run(interactive=False)
        self.assertEqual(exit_code, 1)


if __name__ == '__main__':
    unittest.main()