import json
import os
import logging
import sys

CONFIG_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'config.json')

def get_logger(name: str) -> logging.Logger:
    """Provides a standardized logger for the application."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
        logger.addHandler(handler)
    return logger

logger = get_logger(__name__)

def load_config() -> dict[str, dict]:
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
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        logger.exception(f"Failed to load config from {CONFIG_FILE}")
        return {
            "ebay": {
                "client_id": "",
                "client_secret": "",
                "ru_name": "",
                "token": ""
            }
        }

def save_config(config_data: dict) -> bool:
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, indent=4)
        return True
    except Exception:
        logger.exception(f"Failed to save config to {CONFIG_FILE}")
        return False
