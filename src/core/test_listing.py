import sys
import os
import pprint
import pandas as pd

# Add the src directory to system path to resolve imports correctly
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from core.config import load_config
from core.ebay_api.listing import build_inventory_payload, build_offer_payload

# Mock CSV row based on ebay_listing_template.csv
mock_row = pd.Series({
    "Title": "Mens Vintage Leather Jacket Brown Size L",
    "Description": "Excellent condition vintage leather jacket. Cleaned and ready to wear.",
    "Category ID": "3002",
    "Price": "75.00",
    "Condition (e.g., NEW)": "USED_EXCELLENT",
    "Main Picture (PicURL)": "https://example.com/img1.jpg",
    "Gallery Pictures": "https://example.com/img2.jpg, https://example.com/img3.jpg",
    "Brand": "Vintage",
    "MPN": "VJ1234"
})

config = load_config()

# Mock a saved mapping
mapping = {
    "title": "Title",
    "description": "Description",
    "category_id": "Category ID",
    "price": "Price",
    "condition": "Condition (e.g., NEW)",
    "pic_url": "Main Picture (PicURL)",
    "gallery_urls": "Gallery Pictures",
    "brand": "Brand",
    "mpn": "MPN",
    "custom_1": {"csv_column": "Color", "ebay_name": "Color"}
}

settings = {
    "payment_profile": "12345",
    "return_profile": "67890",
    "shipping_profile": "11121",
    "format": "FIXED_PRICE",
    "location": "New York, US",
    "price_markup_percent": "15" # Testing 15% markup
}

print("=== INVENTORY PAYLOAD ===")
inv_payload = build_inventory_payload(mock_row, mapping, settings)
pprint.pprint(inv_payload)

print("\n=== OFFER PAYLOAD ===")
offer_payload = build_offer_payload("AUTO_TEST_SKU_1", mock_row, mapping, settings)
pprint.pprint(offer_payload)
