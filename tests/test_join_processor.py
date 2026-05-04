import unittest
import pandas as pd
from src.join_processor import JoinProcessor


class TestJoinProcessor(unittest.TestCase):

    def setUp(self):
        self.processor = JoinProcessor()

        # Create test data
        self.employees_data = pd.DataFrame({
            'id': [1, 2, 3],
            'name': ['Alice', 'Bob', 'Charlie'],
            'dept_id': [10, 20, 10]
        })

        self.departments_data = pd.DataFrame({
            'id': [10, 20, 30],
            'dept_name': ['IT', 'HR', 'Finance']
        })

    def test_join_dataframes(self):
        join_config = {
            'left': {'file': 'employees', 'sheet': 'main', 'column': 'C'},  # dept_id
            'right': {'file': 'departments', 'sheet': 'main', 'column': 'A'}  # id
        }

        data = {
            'employees': {'main': self.employees_data},
            'departments': {'main': self.departments_data}
        }

        result = self.processor.join_dataframes(data, [join_config])

        # Check that join was performed
        self.assertIn('employees_main', result)
        self.assertIn('departments_main', result)

        # Check joined data
        joined = result['employees_main']
        self.assertEqual(len(joined), 3)
        self.assertIn('dept_name', joined.columns)

        # Check specific values
        alice_row = joined[joined['name'] == 'Alice']
        self.assertEqual(alice_row['dept_name'].iloc[0], 'IT')

    def test_multiple_joins(self):
        # Additional test data
        projects_data = pd.DataFrame({
            'emp_id': [1, 2, 1],
            'project': ['Project A', 'Project B', 'Project C']
        })

        join_configs = [
            {
                'left': {'file': 'employees', 'sheet': 'main', 'column': 'A'},  # id
                'right': {'file': 'projects', 'sheet': 'main', 'column': 'A'}   # emp_id
            }
        ]

        data = {
            'employees': {'main': self.employees_data},
            'projects': {'main': projects_data}
        }

        result = self.processor.join_dataframes(data, join_configs)

        self.assertIn('employees_main', result)
        self.assertIn('projects_main', result)

        joined = result['employees_main']
        self.assertIn('project', joined.columns)

    def test_join_with_missing_data(self):
        # Test join where some keys don't match
        departments_data_incomplete = pd.DataFrame({
            'id': [10, 20],  # Missing dept_id 30
            'dept_name': ['IT', 'HR']
        })

        join_config = {
            'left': {'file': 'employees', 'sheet': 'main', 'column': 'C'},
            'right': {'file': 'departments', 'sheet': 'main', 'column': 'A'}
        }

        data = {
            'employees': {'main': self.employees_data},
            'departments': {'main': departments_data_incomplete}
        }

        result = self.processor.join_dataframes(data, [join_config])

        joined = result['employees_main']
        # Should still have all employees, but some dept_name will be NaN
        self.assertEqual(len(joined), 3)
        self.assertTrue(joined['dept_name'].isna().any())

    def test_invalid_join_config(self):
        join_config = {
            'left': {'file': 'nonexistent', 'sheet': 'main', 'column': 'A'},
            'right': {'file': 'departments', 'sheet': 'main', 'column': 'A'}
        }

        data = {
            'employees': {'main': self.employees_data},
            'departments': {'main': self.departments_data}
        }

        with self.assertRaises(KeyError):
            self.processor.join_dataframes(data, [join_config])


if __name__ == '__main__':
    unittest.main()