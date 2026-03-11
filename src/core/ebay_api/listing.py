import requests
import json
import logging
import pandas as pd
from core.config import load_config
from core.ebay_api.auth import refresh_access_token

class EbayListingManager:
    """Manages interactions with eBay's Inventory API"""
    
    def __init__(self):
        self.config = load_config()
        self.ebay_config = self.config.get("ebay", {})
        self.listing_defaults = self.config.get("listing_defaults", {})
        # Note: Set exactly to api.sandbox.ebay.com for sandbox testing during development
        self.base_url = "https://api.ebay.com/sell/inventory/v1" 

    def _get_headers(self, retry=False):
        """Constructs headers with current access token. Attempts refresh if instructed."""
        token = self.ebay_config.get("access_token")
        
        # If no token, or if we were told to retry, try refreshing
        if not token or retry:
            success, msg = refresh_access_token()
            if success:
                # Reload config to get the new token
                self.config = load_config()
                self.ebay_config = self.config.get("ebay", {})
                token = self.ebay_config.get("access_token")
            else:
                logging.error(f"Failed to get a valid token: {msg}")
                return None
                
        return {
            "Authorization": f"Bearer {token}",
            "Content-Language": "en-US",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }

    def create_or_replace_inventory_item(self, sku, product_data):
        """
        Creates an inventory item record on eBay.
        This is Step 1 of the new Inventory API flow.
        """
        url = f"{self.base_url}/inventory_item/{sku}"
        headers = self._get_headers()
        
        if not headers:
            return False, "Not authenticated."
            
        try:
            # First attempt
            response = requests.put(url, headers=headers, json=product_data)
            
            # If token expired (401), try refreshing once and retry
            if response.status_code == 401:
                logging.info("Token expired, attempting refresh...")
                headers = self._get_headers(retry=True)
                if headers:
                    response = requests.put(url, headers=headers, json=product_data)
                else:
                    return False, "Token refresh failed."
            
            # Success is usually 204 No Content for successful PUT
            if response.status_code in [200, 204]:
                return True, "Inventory item created/updated successfully."
                
            response.raise_for_status()
            
        except requests.exceptions.RequestException as e:
            error_msg = str(e)
            if e.response is not None:
                try:
                    error_json = e.response.json()
                    error_msg += f" - eBay Error: {json.dumps(error_json)}"
                except:
                    error_msg += f" - Response: {e.response.text}"
            logging.error(f"Failed to create inventory item {sku}: {error_msg}")
            return False, error_msg

    def create_offer(self, offer_data):
        """
        Creates an offer for a previously created inventory item.
        This is Step 2.
        """
        url = f"{self.base_url}/offer"
        headers = self._get_headers()
        
        if not headers:
            return False, None, "Not authenticated."
            
        try:
            response = requests.post(url, headers=headers, json=offer_data)
            
            if response.status_code == 401:
                headers = self._get_headers(retry=True)
                if headers:
                    response = requests.post(url, headers=headers, json=offer_data)
                    
            if response.status_code in [200, 201]:
                result = response.json()
                offer_id = result.get('offerId')
                return True, offer_id, "Offer created successfully."
                
            response.raise_for_status()
            
        except requests.exceptions.RequestException as e:
            error_msg = str(e)
            if e.response is not None:
                try:
                    error_msg += f" - eBay Error: {json.dumps(e.response.json())}"
                except:
                    error_msg += f" - Response: {e.response.text}"
            logging.error(f"Failed to create offer: {error_msg}")
            return False, None, error_msg

    def publish_offer(self, offer_id):
        """
        Publishes the offer, making it a live eBay listing.
        This is Step 3 (Final step).
        """
        url = f"{self.base_url}/offer/{offer_id}/publish"
        headers = self._get_headers()
        
        if not headers:
            return False, None, "Not authenticated."
            
        try:
            response = requests.post(url, headers=headers)
            
            if response.status_code == 401:
                headers = self._get_headers(retry=True)
                if headers:
                    response = requests.post(url, headers=headers)
                    
            if response.status_code == 200:
                result = response.json()
                listing_id = result.get("listingId")
                return True, listing_id, "Offer published successfully."
                
            response.raise_for_status()
            
        except requests.exceptions.RequestException as e:
            error_msg = str(e)
            if e.response is not None:
                try:
                    error_msg += f" - eBay Error: {json.dumps(e.response.json())}"
                except:
                    error_msg += f" - Response: {e.response.text}"
            logging.error(f"Failed to publish offer {offer_id}: {error_msg}")
            return False, None, error_msg

def build_inventory_payload(csv_row, mapping, settings):
    """
    Transforms a single row of CSV data into the JSON structure 
    required by eBay's `inventory_item` endpoint.
    """
    def get_val(ebay_field_name, default=""):
        # The mapping dictionary keys are lowercase (e.g. "title", "pic_url") based on products_view.py
        mapping_value = mapping.get(ebay_field_name, "")
        
        col_name = ""
        # Handle dict format for custom specifics
        if isinstance(mapping_value, dict):
            col_name = mapping_value.get("csv_column", "")
        else:
            col_name = mapping_value
            
        if col_name and col_name in csv_row and col_name != "-- Not Mapped --":
            val = csv_row[col_name]
            return str(val) if not pd.isna(val) else default
        return default

    # 1. Product Details
    title = get_val("title")
    description = get_val("description")
    
    # Image formatting
    main_pic_url = get_val("pic_url")
    image_urls = []
    if main_pic_url:
        image_urls.append(main_pic_url)
        
    gallery_raw = get_val("gallery_urls")
    if gallery_raw:
        # Assuming comma separated URLs
        gallery_list = [url.strip() for url in gallery_raw.split(',') if url.strip()]
        image_urls.extend(gallery_list)

    # Note: If no images are provided, eBay will reject the listing.
    
    # Basic required structure for an InventoryItem
    payload = {
        "product": {
            "title": title[:80], # eBay limit 80 chars
            "description": description,
            "imageUrls": image_urls,
            "aspects": {} # Custom Item specifics go here
        },
        "condition": get_val("condition"),
        "availability": {
            "shipToLocationAvailability": {
                "quantity": 1 # Defaulting to 1 for MVP, can add quantity mapping later
            }
        }
    }
    
    # Brand and MPN are required for many categories
    brand = get_val("brand")
    if brand:
        payload["product"]["aspects"]["Brand"] = [brand]
        
    mpn = get_val("mpn")
    if mpn:
        payload["product"]["mpn"] = mpn

    # TODO: Handle custom item specifics dynamically
    return payload

def build_offer_payload(sku, csv_row, mapping, settings):
    """
    Transforms row data and global settings into an offer payload.
    """
    def get_val(ebay_field_name, default="0"):
        mapping_value = mapping.get(ebay_field_name, "")
        col_name = mapping_value.get("csv_column", "") if isinstance(mapping_value, dict) else mapping_value
        
        if col_name and col_name in csv_row and col_name != "-- Not Mapped --":
            val = csv_row[col_name]
            return str(val) if not pd.isna(val) else default
        return default
        
    try:
        base_price = float(get_val("price"))
    except ValueError:
        base_price = 0.0
        
    markup_pct = float(settings.get("price_markup_percent", 0))
    final_price = base_price * (1 + (markup_pct / 100.0))
    
    category_id = get_val("category_id")

    payload = {
        "sku": sku,
        "marketplaceId": "EBAY_US", # Typically parameterized in production
        "format": settings.get("format", "FIXED_PRICE"),
        "availableQuantity": 1,
        "categoryId": category_id,
        "listingDescription": get_val("description"), # Redundant but sometimes required by Offer API
        "listingPolicies": {
            "paymentPolicyId": settings.get("payment_profile", ""),
            "returnPolicyId": settings.get("return_profile", ""),
            "fulfillmentPolicyId": settings.get("shipping_profile", "")
        },
        "pricingSummary": {
            "price": {
                "currency": "USD",
                "value": f"{final_price:.2f}"
            }
        },
        "merchantLocationKey": settings.get("location", "US") # Assumes location is predefined in eBay account
    }
    return payload
