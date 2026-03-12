import pytest
import pandas as pd
from unittest.mock import MagicMock, patch
from core.ebay_api.listing import EbayListingManager

@pytest.fixture
def mock_df():
    return pd.DataFrame([
        {"Title": "Item 1", "Price": 10, "MPN": "SKU1", "PicURL": "local1.jpg"},
        {"Title": "Item 2", "Price": 20, "MPN": "SKU2", "PicURL": "http://remote2.jpg"}
    ])

@pytest.fixture
def mock_mapping():
    return {
        "title": "Title",
        "price": "Price",
        "mpn": "MPN",
        "pic_url": "PicURL"
    }

@pytest.fixture
def mock_settings():
    return {"markup": 10}

@patch("core.ebay_api.listing.load_config")
@patch("core.ebay_api.listing.time.sleep") # speed up
def test_process_bulk_upload_success(mock_sleep, mock_load, mock_df, mock_mapping, mock_settings):
    mock_load.return_value = {"ebay": {"access_token": "valid"}}
    
    manager = EbayListingManager()
    
    # Mocking internal API calls
    manager.upload_image_to_eps = MagicMock(return_value=(True, "http://ebay-img.com/1"))
    manager.create_or_replace_inventory_item = MagicMock(return_value=(True, "Success"))
    manager.create_offer = MagicMock(return_value=(True, "offer123", "Success"))
    manager.publish_offer = MagicMock(return_value=(True, "listing456", "Success"))
    
    progress_mock = MagicMock()
    
    success, errors = manager.process_bulk_upload(mock_df, mock_mapping, mock_settings, progress_callback=progress_mock)
    
    assert success == 2
    assert errors == 0
    assert manager.upload_image_to_eps.call_count == 1 # Only for local1.jpg
    assert manager.create_or_replace_inventory_item.call_count == 2
    assert manager.create_offer.call_count == 2
    assert manager.publish_offer.call_count == 2
    assert progress_mock.call_count >= 2

@patch("core.ebay_api.listing.load_config")
@patch("core.ebay_api.listing.time.sleep")
def test_process_bulk_upload_with_failures(mock_sleep, mock_load, mock_df, mock_mapping, mock_settings):
    mock_load.return_value = {"ebay": {"access_token": "valid"}}
    
    manager = EbayListingManager()
    
    # Mocking behaviors: 1st success, 2nd fails at inventory
    manager.upload_image_to_eps = MagicMock(return_value=(True, "http://ebay-img.com/1"))
    
    def mock_inv_item(sku, payload):
        if sku == "SKU1": return (True, "Success")
        return (False, "API Error")
        
    manager.create_or_replace_inventory_item = MagicMock(side_effect=mock_inv_item)
    manager.create_offer = MagicMock(return_value=(True, "offer123", "Success"))
    manager.publish_offer = MagicMock(return_value=(True, "listing456", "Success"))
    
    success, errors = manager.process_bulk_upload(mock_df, mock_mapping, mock_settings)
    
    assert success == 1
    assert errors == 1
    assert manager.create_offer.call_count == 1 # Second row skipped
