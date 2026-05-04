import unittest
from src.utils import (
    resolve_placeholders, apply_mask, safe_filename,
    evaluate_filter, expand_variables
)


class TestUtils(unittest.TestCase):

    def test_resolve_placeholders_basic(self):
        """Тест базового разрешения плейсхолдеров."""
        row_data = {'name': 'John', 'age': 30}
        current_date = '2023-01-01'

        text = "Hello {{name}}, you are {{age}} years old. Today is {{current_date}}"
        result = resolve_placeholders(text, row_data, current_date)

        self.assertEqual(result, "Hello John, you are 30 years old. Today is 2023-01-01")

    def test_resolve_placeholders_with_transformations(self):
        """Тест разрешения плейсхолдеров с трансформациями."""
        row_data = {'name': 'John'}
        current_date = '2023-01-01'
        transformations = {'full_name': 'JOHN DOE'}

        text = "Name: {{full_name}}, Original: {{name}}"
        result = resolve_placeholders(text, row_data, current_date, transformations)

        self.assertEqual(result, "Name: JOHN DOE, Original: John")

    def test_resolve_placeholders_with_variables(self):
        """Тест разрешения плейсхолдеров с переменными."""
        row_data = {'name': 'John'}
        current_date = '2023-01-01'
        variables = {'company': 'ABC Corp'}

        text = "Employee {{name}} works at {{variables.company}}"
        result = resolve_placeholders(text, row_data, current_date, variables=variables)

        self.assertEqual(result, "Employee John works at ABC Corp")

    def test_resolve_placeholders_missing(self):
        """Тест разрешения отсутствующих плейсхолдеров."""
        row_data = {'name': 'John'}
        current_date = '2023-01-01'

        text = "Hello {{name}}, {{missing_field}}"
        result = resolve_placeholders(text, row_data, current_date)

        self.assertEqual(result, "Hello John, ")

    def test_apply_mask_phone(self):
        """Тест применения маски к телефону."""
        result = apply_mask('79991234567', '+7 (***) ***-**-**')
        self.assertEqual(result, '+7 (999) 123-45-67')

    def test_apply_mask_snils(self):
        """Тест применения маски к СНИЛС."""
        result = apply_mask('12345678901', '***-***-*** **')
        self.assertEqual(result, '123-456-789 01')

    def test_apply_mask_short_value(self):
        """Тест применения маски к короткому значению."""
        result = apply_mask('123', '***-***')
        self.assertEqual(result, '123-')

    def test_apply_mask_long_value(self):
        """Тест применения маски к длинному значению."""
        result = apply_mask('123456789', '***-***')
        self.assertEqual(result, '123-456')

    def test_apply_mask_none_value(self):
        """Тест применения маски к None значению."""
        result = apply_mask(None, '***-***')
        self.assertEqual(result, '')

    def test_safe_filename(self):
        """Тест безопасного имени файла."""
        result = safe_filename('file<>:"/\\|?*name.txt')
        self.assertEqual(result, 'file________name.txt')

    def test_safe_filename_with_spaces(self):
        """Тест безопасного имени файла с пробелами."""
        result = safe_filename('  file name  .txt')
        self.assertEqual(result, 'file name.txt')

    def test_safe_filename_empty(self):
        """Тест безопасного имени файла для пустой строки."""
        result = safe_filename('')
        self.assertEqual(result, 'unnamed')

    def test_evaluate_filter_equal(self):
        """Тест фильтра равенства."""
        row = {'status': 'active', 'age': 25}
        self.assertTrue(evaluate_filter(row, "status == 'active'"))
        self.assertFalse(evaluate_filter(row, "status == 'inactive'"))

    def test_evaluate_filter_numeric(self):
        """Тест числового фильтра."""
        row = {'age': 25, 'score': 85.5}
        self.assertTrue(evaluate_filter(row, "age > 20"))
        self.assertTrue(evaluate_filter(row, "score >= 85"))
        self.assertFalse(evaluate_filter(row, "age < 20"))

    def test_evaluate_filter_contains(self):
        """Тест фильтра contains."""
        row = {'name': 'John Doe', 'email': 'john@example.com'}
        self.assertTrue(evaluate_filter(row, "name contains 'John'"))
        self.assertTrue(evaluate_filter(row, "email contains '@'"))
        self.assertFalse(evaluate_filter(row, "name contains 'Jane'"))

    def test_evaluate_filter_startswith(self):
        """Тест фильтра startswith."""
        row = {'name': 'John Doe'}
        self.assertTrue(evaluate_filter(row, "name startswith 'John'"))
        self.assertFalse(evaluate_filter(row, "name startswith 'Jane'"))

    def test_evaluate_filter_endswith(self):
        """Тест фильтра endswith."""
        row = {'file': 'document.pdf'}
        self.assertTrue(evaluate_filter(row, "file endswith '.pdf'"))
        self.assertFalse(evaluate_filter(row, "file endswith '.doc'"))

    def test_evaluate_filter_invalid(self):
        """Тест невалидного фильтра."""
        row = {'name': 'John'}
        # Неверный фильтр должен возвращать True (пропустить)
        self.assertTrue(evaluate_filter(row, "invalid filter"))

    def test_expand_variables(self):
        """Тест расширения переменных."""
        variables = {'base_path': '/data', 'year': 2023}
        text = "Path: {{base_path}}/files/{{year}}"
        result = expand_variables(text, variables)
        self.assertEqual(result, "Path: /data/files/2023")

    def test_expand_variables_missing(self):
        """Тест расширения отсутствующих переменных."""
        variables = {'base_path': '/data'}
        text = "Path: {{base_path}}/{{missing}}"
        result = expand_variables(text, variables)
        self.assertEqual(result, "Path: /data/")

    def test_expand_variables_empty(self):
        """Тест расширения переменных в пустом тексте."""
        variables = {'test': 'value'}
        result = expand_variables('', variables)
        self.assertEqual(result, '')


if __name__ == '__main__':
    unittest.main()