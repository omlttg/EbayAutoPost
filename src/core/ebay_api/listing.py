import requests
import json
import logging
import pandas as pd
import os
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from core.config import load_config, get_logger
from core.ebay_api.auth import refresh_access_token

logger = get_logger(__name__)

class EbayListingManager:
    """Manages interactions with eBay's Inventory API"""
    
    def __init__(self):
        self.config = load_config()
        self.ebay_config = self.config.get("ebay", {})
        self.listing_defaults = self.config.get("listing_defaults", {})
        # Note: Set exactly to api.sandbox.ebay.com for sandbox testing during development
        self.base_url = "https://api.ebay.com/sell/inventory/v1" 
        self.trading_url = "https://api.ebay.com/ws/api.dll"
        self.session = requests.Session()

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
            response = self.session.put(url, headers=headers, json=product_data)
            
            # If token expired (401), try refreshing once and retry
            if response.status_code == 401:
                logging.info("Token expired, attempting refresh...")
                headers = self._get_headers(retry=True)
                if headers:
                    response = self.session.put(url, headers=headers, json=product_data)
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
            response = self.session.post(url, headers=headers, json=offer_data)
            
            if response.status_code == 401:
                headers = self._get_headers(retry=True)
                if headers:
                    response = self.session.post(url, headers=headers, json=offer_data)
                    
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
            response = self.session.post(url, headers=headers)
            
            if response.status_code == 401:
                headers = self._get_headers(retry=True)
                if headers:
                    response = self.session.post(url, headers=headers)
                    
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

    def upload_image_to_eps(self, image_path):
        """
        Uploads a local image file to eBay Picture Services (EPS) using the Trading API.
        Returns the EPS URL (e.g., https://i.ebayimg.com/...) which can be used in the Inventory API.
        """
        if not os.path.exists(image_path):
            return False, f"Image not found at path: {image_path}"
            
        token = self.ebay_config.get("access_token")
        if not token:
            return False, "Not authenticated."
            
        # The XML Payload defining the request
        xml_payload = f"""<?xml version="1.0" encoding="utf-8"?>
<UploadSiteHostedPicturesRequest xmlns="urn:ebay:apis:eBLBaseComponents">
  <Version>1199</Version>
</UploadSiteHostedPicturesRequest>"""

        headers = {
            "X-EBAY-API-SITEID": "0", # US Site
            "X-EBAY-API-CALL-NAME": "UploadSiteHostedPictures",
            "X-EBAY-API-COMPATIBILITY-LEVEL": "1199",
            "X-EBAY-API-IAF-TOKEN": token, # OAuth token injection
        }
        
        try:
            with open(image_path, "rb") as f:
                image_data = f.read()
                
            # Multipart form data structure required by eBay
            files = {
                'XML Payload': ('', xml_payload, 'application/xml'),
                'file': (os.path.basename(image_path), image_data, 'application/octet-stream')
            }
            
            response = self.session.post(self.trading_url, headers=headers, files=files)
            
            # If token expired (HTTP 200 with specific XML error, or 401 depending on gateway)
            if response.status_code == 401 or ('<ErrorCode>21917053</ErrorCode>' in response.text):
                logger.info("Token might be expired, attempting refresh for Image Upload...")
                success, _ = refresh_access_token()
                if success:
                    self.config = load_config()
                    self.ebay_config = self.config.get("ebay", {})
                    token = self.ebay_config.get("access_token")
                    headers["X-EBAY-API-IAF-TOKEN"] = token
                    
                    # Re-open file and retry
                    with open(image_path, "rb") as f:
                        image_data = f.read()
                    files = {
                        'XML Payload': ('', xml_payload, 'application/xml'),
                        'file': (os.path.basename(image_path), image_data, 'application/octet-stream')
                    }
                    response = self.session.post(self.trading_url, headers=headers, files=files)
                else:
                    return False, "Token refresh failed during image upload."
            
            # Parse XML response
            if response.status_code == 200:
                root = ET.fromstring(response.text)
                ack = root.find('.//{urn:ebay:apis:eBLBaseComponents}Ack')
                
                if ack is not None and ack.text in ['Success', 'Warning']:
                    url_node = root.find('.//{urn:ebay:apis:eBLBaseComponents}SiteHostedPictureDetails/{urn:ebay:apis:eBLBaseComponents}FullURL')
                    if url_node is not None and url_node.text:
                        return True, url_node.text
                
                # If we get here, it wasn't a success. Extract error message.
                error_msgs = []
                for error in root.findall('.//{urn:ebay:apis:eBLBaseComponents}Errors'):
                    msg = error.find('{urn:ebay:apis:eBLBaseComponents}LongMessage')
                    if msg is not None:
                        error_msgs.append(msg.text)
                
                return False, f"eBay API Error: {' | '.join(error_msgs) if error_msgs else 'Unknown XML Error'}"

            response.raise_for_status()
            
        except ET.ParseError as e:
            return False, f"Failed to parse XML response from eBay: {e}"
        except Exception as e:
            return False, f"Failed to upload image {image_path}: {e}"

    def process_bulk_upload(self, df, mapping, settings, progress_callback=None):
        """
        Orchestrates the bulk upload process.
        :param df: Pandas DataFrame containing product data.
        :param mapping: Dictionary mapping eBay fields to CSV columns.
        :param settings: Global listing settings.
        :param progress_callback: Optional callable(current_index, total, status_text)
        :return: (success_count, error_count)
        """
        success_count = 0
        error_count = 0
        total_rows = len(df)
        
        # Re-fetch latest config to ensure we have fresh tokens
        self.config = load_config()
        self.ebay_config = self.config.get("ebay", {})

        for index, row in df.iterrows():
            status_text = f"Processing item {index + 1} of {total_rows}..."
            if progress_callback:
                progress_callback(index, total_rows, status_text)
                
            try:
                sku_col = mapping.get("mpn")
                if sku_col and sku_col in row and str(row[sku_col]).strip():
                    sku = str(row[sku_col]).strip().replace(" ", "-")
                else:
                    sku = f"AUTO_SKU_{int(time.time())}_{index}"
                    
                # Process Main Image
                pic_col = mapping.get("pic_url")
                if pic_col and pic_col in row:
                    img_path = str(row[pic_col]).strip()
                    if img_path and not img_path.startswith("http"):
                        if progress_callback:
                            progress_callback(index, total_rows, f"Uploading local main image: {img_path}...")
                        success, eps_url = self.upload_image_to_eps(img_path)
                        if success:
                            row[pic_col] = eps_url
                        else:
                            logger.warning(f"Failed to upload main image {img_path}: {eps_url}")

                # Process Gallery Images in Parallel
                gallery_col = mapping.get("gallery_urls")
                if gallery_col and gallery_col in row:
                    gallery_str = str(row[gallery_col]).strip()
                    if gallery_str:
                        paths_to_upload = [u.strip() for u in gallery_str.split(',') if u.strip()]
                        new_urls = [None] * len(paths_to_upload)
                        
                        # Upload local files in parallel
                        with ThreadPoolExecutor(max_workers=5) as executor:
                            future_to_idx = {}
                            for i, img_path in enumerate(paths_to_upload):
                                if not img_path.startswith("http"):
                                    future_to_idx[executor.submit(self.upload_image_to_eps, img_path)] = i
                                else:
                                    new_urls[i] = img_path
                            
                            for future in as_completed(future_to_idx):
                                idx = future_to_idx[future]
                                success, eps_url = future.result()
                                new_urls[idx] = eps_url if success else paths_to_upload[idx]
                                if not success:
                                    logger.warning(f"Failed gallery upload: {eps_url}")

                        row[gallery_col] = ",".join([u for u in new_urls if u])
                        
                if progress_callback:
                    progress_callback(index, total_rows, status_text)

                # Step 1: Inventory
                inv_payload = build_inventory_payload(row, mapping, settings)
                success, msg = self.create_or_replace_inventory_item(sku, inv_payload)
                if not success:
                    error_count += 1
                    logger.error(f"Row {index+1} failed at Inventory step: {msg}")
                    continue
                    
                # Step 2: Offer
                offer_payload = build_offer_payload(sku, row, mapping, settings)
                success, offer_id, msg = self.create_offer(offer_payload)
                if not success:
                    error_count += 1
                    logger.error(f"Row {index+1} failed at Offer step: {msg}")
                    continue
                    
                # Step 3: Publish
                success, listing_id, msg = self.publish_offer(offer_id)
                if success:
                    success_count += 1
                    logger.info(f"Row {index+1} Successfully Published! Listing ID: {listing_id}")
                else:
                    error_count += 1
                    logger.error(f"Row {index+1} failed at Publish step (Created Offer {offer_id}): {msg}")
                    
            except Exception as e:
                error_count += 1
                logger.exception(f"Exception processing row {index+1}: {e}")
                
            time.sleep(1.0)
            
        return success_count, error_count

def validate_listings(df, mapping, settings):
    """
    Performs pre-flight validation on the product data.
    Returns a list of error dictionaries: [{"row": index, "field": name, "message": msg}]
    """
    errors = []
    for index, row in df.iterrows():
        # 1. Title Check
        title_col = mapping.get("title")
        if title_col and title_col in row:
            title = str(row[title_col]).strip()
            if not title:
                errors.append({"row": index + 1, "field": "Title", "message": "Title is empty."})
            elif len(title) > 80:
                errors.append({"row": index + 1, "field": "Title", "message": f"Title too long ({len(title)}/80)."})
        else:
            errors.append({"row": index + 1, "field": "Title", "message": "Title column not mapped."})

        # 2. Price Check
        price_col = mapping.get("price")
        if price_col and price_col in row:
            try:
                price_val = float(str(row[price_col]).strip().replace('$', '').replace(',', ''))
                if price_val <= 0:
                    errors.append({"row": index + 1, "field": "Price", "message": "Price must be greater than 0."})
            except ValueError:
                errors.append({"row": index + 1, "field": "Price", "message": "Invalid price format."})
        else:
            errors.append({"row": index + 1, "field": "Price", "message": "Price column not mapped."})

        # 3. Category Check
        cat_col = mapping.get("category_id")
        if not cat_col or cat_col not in row or not str(row[cat_col]).strip():
            errors.append({"row": index + 1, "field": "Category", "message": "Category ID is missing or not mapped."})

        # 4. Image Check
        pic_col = mapping.get("pic_url")
        if pic_col and pic_col in row:
            img_path = str(row[pic_col]).strip()
            if not img_path:
                errors.append({"row": index + 1, "field": "Image", "message": "Main Picture URL is empty."})
            elif not img_path.startswith("http"):
                if not os.path.exists(img_path):
                    errors.append({"row": index + 1, "field": "Image", "message": f"Local image not found: {img_path}"})
        else:
            errors.append({"row": index + 1, "field": "Image", "message": "Main Picture column not mapped."})

    return errors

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
