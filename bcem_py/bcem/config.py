import yaml
import os
import re

class Config:
    def __init__(self, data):
        self.azure = data.get('azure', {})
        self.database = data.get('database', {})
        self.service_definitions = data.get('serviceDefinitions', {})
        self.scan = data.get('scan', {})

        # Validate required fields
        if not all([self.azure.get('tenant_id'), self.azure.get('client_id'), self.azure.get('client_secret'), self.database.get('path')]):
            raise ValueError("Missing required configuration fields")

    @property
    def scan_interval_seconds(self):
        interval = self.scan.get('interval', '30m')
        return parse_duration(interval)

def parse_duration(duration_str):
    """
    Parses a duration string like "30m", "1h", "10s" into seconds.
    """
    if isinstance(duration_str, int):
        return duration_str # Already in seconds? Or maybe nanoseconds if from Go? Assuming string for now.

    match = re.match(r'^(\d+)([smh])$', duration_str)
    if not match:
        # Fallback/Error. Maybe it's just a number (seconds)?
        try:
            return int(duration_str)
        except ValueError:
            raise ValueError(f"Invalid duration format: {duration_str}")

    value = int(match.group(1))
    unit = match.group(2)

    if unit == 's':
        return value
    elif unit == 'm':
        return value * 60
    elif unit == 'h':
        return value * 3600
    return 0

def load_config(filepath):
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Configuration file not found: {filepath}")

    with open(filepath, 'r') as f:
        data = yaml.safe_load(f)

    config = Config(data)

    # Resolve relative paths based on the config file's location
    base_dir = os.path.dirname(os.path.abspath(filepath))

    # Database path
    db_path = config.database.get('path')
    if db_path and not os.path.isabs(db_path):
        config.database['path'] = os.path.normpath(os.path.join(base_dir, db_path))

    # Service definitions path
    rules_path = config.service_definitions.get('path')
    if rules_path and not os.path.isabs(rules_path):
        config.service_definitions['path'] = os.path.normpath(os.path.join(base_dir, rules_path))

    return config
