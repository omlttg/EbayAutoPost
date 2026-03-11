import pytest
import os
import json
from core.config import load_config, save_config
import core.config

def test_load_and_save_config(tmp_path, mocker):
    # Mock CONFIG_FILE to point to our temp directory so we don't mess with real config
    mock_config_file = tmp_path / "mock_config.json"
    mocker.patch('core.config.CONFIG_FILE', str(mock_config_file))
    
    # Load config (should create default if not exists, but since file doesn't exist it returns default dict)
    config = load_config()
    assert isinstance(config, dict)
    assert "ebay" in config
    
    # Modify config and save it to the mocked file location
    config["ebay"]["app_id"] = "TEST_APP_ID"
    success = save_config(config)
    assert success is True
    
    # Reload config to verify it actually saved to the mock file
    new_config = load_config()
    assert new_config["ebay"]["app_id"] == "TEST_APP_ID"

def test_save_config_error(mocker):
    # Force an IOError to test exception handling
    mocker.patch('builtins.open', side_effect=IOError("Mock permission denied"))
    success = save_config({})
    assert success is False
