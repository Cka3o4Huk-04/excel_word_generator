import unittest
import os
import tempfile
import json
import yaml
from src.config_loader import ConfigLoader


class TestConfigLoader(unittest.TestCase):

    def setUp(self):
        self.loader = ConfigLoader()
        self.test_config = {
            "master": "employees",
            "files": {
                "employees": {
                    "path": "data/employees.xlsx",
                    "alias": "employees",
                    "sheets": ["main"]
                }
            },
            "joins": []
        }

    def test_load_json_config(self):
        # Create temporary JSON file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(self.test_config, f)
            json_file = f.name

        try:
            config = self.loader.load_config(json_file)
            self.assertEqual(config['master'], 'employees')
            self.assertIn('employees', config['files'])
        finally:
            os.unlink(json_file)

    def test_load_yaml_config(self):
        # Create temporary YAML file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(self.test_config, f)
            yaml_file = f.name

        try:
            config = self.loader.load_config(yaml_file)
            self.assertEqual(config['master'], 'employees')
            self.assertIn('employees', config['files'])
        finally:
            os.unlink(yaml_file)

    def test_validate_config_valid(self):
        self.loader.validate_config(self.test_config)
        # Should not raise exception

    def test_validate_config_missing_master(self):
        invalid_config = self.test_config.copy()
        del invalid_config['master']
        with self.assertRaises(ValueError):
            self.loader.validate_config(invalid_config)

    def test_validate_config_missing_files(self):
        invalid_config = self.test_config.copy()
        del invalid_config['files']
        with self.assertRaises(ValueError):
            self.loader.validate_config(invalid_config)

    def test_load_nonexistent_file(self):
        with self.assertRaises(FileNotFoundError):
            self.loader.load_config('nonexistent.json')


if __name__ == '__main__':
    unittest.main()