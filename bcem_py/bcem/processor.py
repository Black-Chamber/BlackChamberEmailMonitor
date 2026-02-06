import os
import yaml
import re
import logging

class Condition:
    def __init__(self, data):
        self.field = data.get('field')
        self.regex = data.get('regex')

class Rule:
    def __init__(self, data):
        self.name = data.get('name')
        self.conditions = [Condition(c) for c in data.get('conditions', [])]
        self.confidence = data.get('confidence')

class ServiceRules:
    def __init__(self, data):
        self.service = data.get('service')
        self.rules = [Rule(r) for r in data.get('rules', [])]

def load_all_rules(folder):
    all_rules = []
    if not os.path.exists(folder):
        raise FileNotFoundError(f"Rules folder not found: {folder}")

    for root, dirs, files in os.walk(folder):
        for file in files:
            if file.endswith(".yaml") or file.endswith(".yml"):
                path = os.path.join(root, file)
                try:
                    with open(path, 'r') as f:
                        data = yaml.safe_load(f)
                        if data:
                            all_rules.append(ServiceRules(data))
                except Exception as e:
                    logging.error(f"Error loading rules from {path}: {e}")
    return all_rules

def process_messages(messages, all_rules, db):
    matches = []
    for msg in messages:
        for service_rules in all_rules:
            for rule in service_rules.rules:
                if check_conditions(msg, rule.conditions):
                    match_desc = f"Matched rule: {rule.name} for service: {service_rules.service} with confidence {rule.confidence}"
                    matches.append(match_desc)

                    # Insert into DB
                    msg_id = msg.get('MessageId')
                    recipient = msg.get('RecipientAddress')

                    if msg_id and recipient:
                        db.insert_match(msg_id, recipient, service_rules.service, rule.name, rule.confidence)
                    else:
                        logging.warning(f"Skipping match insertion due to missing ID or recipient. Msg: {msg}")
    return matches

def check_conditions(msg, conditions):
    for condition in conditions:
        field_value = get_field_value(msg, condition.field)
        if not field_value:
            # If field is empty and regex is defined, it fails
            return False

        if condition.regex:
            if not re.search(condition.regex, field_value):
                 return False
    return True

def get_field_value(msg, field):
    val = msg.get(field)
    if val is None:
        if field in ['ToIP', 'FromIP']:
            return "undefined"
        return ""
    return str(val)
