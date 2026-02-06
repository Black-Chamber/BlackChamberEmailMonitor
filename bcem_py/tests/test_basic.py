import unittest
import os
import yaml
import tempfile
import sys

# Add parent directory to path to import bcem
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from bcem import config, processor

class TestConfig(unittest.TestCase):
    def test_load_config(self):
        config_data = {
            'azure': {
                'tenant_id': 'tid',
                'client_id': 'cid',
                'client_secret': 'sec'
            },
            'database': {
                'path': './db'
            },
            'serviceDefinitions': {
                'path': './rules'
            },
            'scan': {
                'interval': '1m'
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            config_path = f.name

        try:
            cfg = config.load_config(config_path)
            self.assertEqual(cfg.azure['tenant_id'], 'tid')
            self.assertEqual(cfg.scan_interval_seconds, 60)

            # Check path resolution (assuming config is in /tmp/...)
            expected_db_path = os.path.normpath(os.path.join(os.path.dirname(config_path), './db'))
            self.assertEqual(cfg.database['path'], expected_db_path)
        finally:
            os.remove(config_path)

class TestProcessor(unittest.TestCase):
    def test_check_conditions_match(self):
        msg = {'SenderAddress': 'test@dropbox.com', 'Subject': 'Shared file'}
        conditions = [
            processor.Condition({'field': 'SenderAddress', 'regex': '^.*@dropbox.com$'})
        ]
        self.assertTrue(processor.check_conditions(msg, conditions))

    def test_check_conditions_no_match(self):
        msg = {'SenderAddress': 'test@google.com', 'Subject': 'Shared file'}
        conditions = [
            processor.Condition({'field': 'SenderAddress', 'regex': '^.*@dropbox.com$'})
        ]
        self.assertFalse(processor.check_conditions(msg, conditions))

    def test_check_conditions_multiple(self):
        msg = {'SenderAddress': 'test@dropbox.com', 'Subject': 'Here is a shared file'}
        conditions = [
            processor.Condition({'field': 'SenderAddress', 'regex': '^.*@dropbox.com$'}),
            processor.Condition({'field': 'Subject', 'regex': '.*shared file.*'})
        ]
        self.assertTrue(processor.check_conditions(msg, conditions))

    def test_check_conditions_multiple_fail(self):
        msg = {'SenderAddress': 'test@dropbox.com', 'Subject': 'Hello world'}
        conditions = [
            processor.Condition({'field': 'SenderAddress', 'regex': '^.*@dropbox.com$'}),
            processor.Condition({'field': 'Subject', 'regex': '.*shared file.*'})
        ]
        self.assertFalse(processor.check_conditions(msg, conditions))

if __name__ == '__main__':
    unittest.main()
