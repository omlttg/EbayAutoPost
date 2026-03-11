import json
import os
import logging

CONFIG_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'config.json')

def load_config():
    if not os.path.exists(CONFIG_FILE):
        return {
            "ebay": {
                "client_id": "",
                "client_secret": "",
                "ru_name": "",
                "token": ""
            }
        }
    try:
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    except Exception as e:
        logging.error(f"Error loading config: {e}")
        return {
            "ebay": {
                "client_id": "",
                "client_secret": "",
                "ru_name": "",
                "token": ""
            }
        }

def save_config(config_data):
    try:
        with open(CONFIG_FILE, 'w') as f:
            json.dump(config_data, f, indent=4)
        return True
    except Exception as e:
        logging.error(f"Error saving config: {e}")
        return False
