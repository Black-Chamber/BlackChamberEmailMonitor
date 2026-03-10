import argparse
import sys
import logging
import time
import datetime
from bcem import config, storage, m365, processor

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    parser = argparse.ArgumentParser(description="Black Chamber Email Monitor")
    parser.add_argument('--cfg', default="../../config/config.yaml", help="Path to the configuration file")
    args = parser.parse_args()

    try:
        app_config = config.load_config(args.cfg)
    except Exception as e:
        logging.fatal(f"Failed to load configuration: {e}")
        sys.exit(1)

    try:
        db = storage.Storage(app_config.database.get('path'))
    except Exception as e:
        logging.fatal(f"Failed to initialize database: {e}")
        sys.exit(1)

    try:
        instance = m365.M365Instance(app_config)
    except Exception as e:
        logging.fatal(f"Failed to initialize M365 instance: {e}")
        sys.exit(1)

    try:
        all_rules = processor.load_all_rules(app_config.service_definitions.get('path'))
    except Exception as e:
        logging.fatal(f"Failed to load detection rules: {e}")
        sys.exit(1)

    # Initial trace: 6 hours ago to now
    # Use UTC
    initial_start_time = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=6)

    try:
        scheduled_start_time = process_instance(instance, all_rules, db, initial_start_time)
    except Exception as e:
        logging.fatal(f"Failed to initial process instance: {e}")
        sys.exit(1)

    scheduled_processing(instance, all_rules, db, app_config.scan_interval_seconds, scheduled_start_time)

def process_instance(instance, all_rules, db, start_time):
    end_time = datetime.datetime.now(datetime.timezone.utc)

    # Check if start_time is naive, assume UTC if so
    if start_time.tzinfo is None:
        start_time = start_time.replace(tzinfo=datetime.timezone.utc)

    # Lookup
    try:
        results = instance.perform_lookup(start_time, end_time)
    except Exception as e:
        logging.error(f"Error performing lookup for tenant {instance.tenant_id}: {e}")
        raise e

    # Process
    matches = processor.process_messages(results, all_rules, db)

    logging.info(f"Processing complete for tenant {instance.tenant_id}. Matches found: {len(matches)}")
    for match in matches:
        logging.info(match)

    return end_time

def scheduled_processing(instance, all_rules, db, interval_seconds, start_time):
    while True:
        time.sleep(interval_seconds)
        try:
            end_time = process_instance(instance, all_rules, db, start_time)
            start_time = end_time
        except Exception as e:
            logging.error(f"Error processing instance {instance.tenant_id}: {e}")
            continue

if __name__ == "__main__":
    main()
