import sqlite3
import os
import datetime
import logging

class Storage:
    def __init__(self, db_path_dir):
        # Create directory if it doesn't exist? Go code doesn't do this explicitly,
        # but os.Open("sqlite", dbPath) might fail if dir missing.
        # The Config resolving logic ensures the path points to a directory usually.
        # But wait, config.database.path is a directory in Go: `dbPath := path + "/BCEM.db"`.

        if not os.path.exists(db_path_dir):
             try:
                 os.makedirs(db_path_dir, exist_ok=True)
             except OSError as e:
                 logging.error(f"Failed to create database directory {db_path_dir}: {e}")
                 # Proceeding might fail if dir doesn't exist, but maybe we can't do much else.

        db_file = os.path.join(db_path_dir, "BCEM.db")

        if not os.path.exists(db_file):
            logging.info(f"Database file does not exist. Creating: {db_file}")

        self.conn = sqlite3.connect(db_file)
        self.ensure_schema()

    def ensure_schema(self):
        schema = """
        -- Matches Table
        CREATE TABLE IF NOT EXISTS Matches (
            match_id INTEGER PRIMARY KEY AUTOINCREMENT,
            message_id TEXT NOT NULL,
            recipient TEXT NOT NULL,
            service TEXT NOT NULL,
            rule_name TEXT NOT NULL,
            confidence_level INTEGER NOT NULL,
            matched_time DATETIME NOT NULL,
            FOREIGN KEY (message_id) REFERENCES Messages (message_id),
            FOREIGN KEY (rule_name) REFERENCES DetectionRules (rule_name)
        );

        -- Index for faster lookups in Matches
        CREATE INDEX IF NOT EXISTS idx_matches_confidence ON Matches (confidence_level);
        """
        try:
            self.conn.executescript(schema)
            self.conn.commit()
        except sqlite3.Error as e:
            raise RuntimeError(f"Failed to ensure database schema: {e}")

    def insert_match(self, message_id, recipient, service, rule_name, confidence):
        query = """
        INSERT OR IGNORE INTO Matches (message_id, recipient, service, rule_name, confidence_level, matched_time)
        VALUES (?, ?, ?, ?, ?, ?);
        """
        try:
            self.conn.execute(query, (message_id, recipient, service, rule_name, confidence, datetime.datetime.now(datetime.timezone.utc)))
            self.conn.commit()
        except sqlite3.Error as e:
            logging.error(f"Failed to insert match: {e}")

    def close(self):
        self.conn.close()
