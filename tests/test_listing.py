import pytest
import pandas as pd
from core.ebay_api.listing import build_inventory_payload, build_offer_payload

@pytest.fixture
def mock_settings():
    return {
        "payment_profile": "123",
        "return_profile": "456",
        "shipping_profile": "789",
        "format": "FIXED_PRICE",
        "duration": "GTC",
        "location": "US",
        "price_markup_percent": "15"
    }

@pytest.fixture
def mock_mapping():
    return {
        "title": "Title",
        "description": "Description",
        "category_id": "Category ID",
        "price": "Price",
        "condition": "Condition",
        "pic_url": "Main Picture (PicURL)",
        "gallery_urls": "Gallery Pictures",
        "brand": "Brand",
        "mpn": "MPN",
        "custom_1": {"csv_column": "Color", "ebay_name": "Color"},
        "custom_2": {"csv_column": "Size", "ebay_name": "Size"}
    }

def test_build_inventory_payload(mock_mapping, mock_settings):
    csv_row = pd.Series({
        "Title": "Test Product",
        "Description": "<p>Test Description</p>",
        "Condition": "NEW",
        "Main Picture (PicURL)": "http://example.com/main.jpg",
        "Gallery Pictures": "http://example.com/g1.jpg, http://example.com/g2.jpg",
        "Brand": "TestBrand",
        "MPN": "12345",
        "Color": "Red",
        "Size": "L"
    })
    
    payload = build_inventory_payload(csv_row, mock_mapping, mock_settings)
    
    assert payload["condition"] == "NEW"
    assert payload["product"]["title"] == "Test Product"
    assert payload["product"]["description"] == "<p>Test Description</p>"
    assert payload["product"]["imageUrls"][0] == "http://example.com/main.jpg"
    assert len(payload["product"]["imageUrls"]) == 3 # main + 2 gallery
    assert payload["product"]["aspects"]["Brand"] == ["TestBrand"]
    assert payload["product"]["mpn"] == "12345"

def test_build_offer_payload_price_markup(mock_mapping, mock_settings):
    csv_row = pd.Series({
        "Category ID": "9999",
        "Price": 100.0,
        "Description": "Desc"
    })
    
    # 100 + 15% markup = 115.00
    payload = build_offer_payload("TEST_SKU", csv_row, mock_mapping, mock_settings)
    
    assert payload["sku"] == "TEST_SKU"
    assert payload["categoryId"] == "9999"
    assert payload["pricingSummary"]["price"]["value"] == "115.00"
    assert payload["listingPolicies"]["paymentPolicyId"] == "123"

def test_build_offer_payload_missing_price(mock_mapping, mock_settings):
    csv_row = pd.Series({
        "Category ID": "9999",
        "Description": "Desc"
        # Price missing
    })
    
    payload = build_offer_payload("TEST_SKU", csv_row, mock_mapping, mock_settings)
    assert payload["pricingSummary"]["price"]["value"] == "0.00"

def test_build_inventory_payload_missing_images(mock_mapping, mock_settings):
    csv_row = pd.Series({
        "Title": "Test Product",
    })
    payload = build_inventory_payload(csv_row, mock_mapping, mock_settings)
    # Should handle gracefully, returning empty list
    assert getattr(payload["product"], "imageUrls", []) == [] or payload["product"]["imageUrls"] == []
