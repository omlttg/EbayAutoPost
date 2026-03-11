import base64
import requests
import os
import json
import logging
import urllib.parse
from core.config import load_config, save_config

def get_oauth_url(client_id, ru_name):
    """Generates the eBay consent URL for the user to grant access"""
    # Using the production endpoint (change to sandbox.ebay.com for testing)
    base_url = "https://auth.ebay.com/oauth2/authorize"
    scope_list = [
        "https://api.ebay.com/oauth/api_scope",
        "https://api.ebay.com/oauth/api_scope/sell.inventory",
        "https://api.ebay.com/oauth/api_scope/sell.item",
        "https://api.ebay.com/oauth/api_scope/sell.marketing"
    ]
    scopes = urllib.parse.quote(" ".join(scope_list))

    # Add environment variable or config switch for Sandbox vs Prod in future
    url = f"{base_url}?client_id={client_id}&response_type=code&redirect_uri={ru_name}&scope={scopes}"
    return url

def exchange_code_for_token(client_id, client_secret, ru_name, auth_code):
    """Exchanges the authorization code for an access/refresh token"""
    token_url = "https://api.ebay.com/identity/v1/oauth2/token"
    
    # Create Basic Auth header
    credentials = f"{client_id}:{client_secret}"
    encoded_credentials = base64.b64encode(credentials.encode()).decode()
    
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Authorization": f"Basic {encoded_credentials}"
    }
    
    payload = {
        "grant_type": "authorization_code",
        "code": auth_code,
        "redirect_uri": ru_name
    }
    
    try:
        response = requests.post(token_url, headers=headers, data=payload)
        response.raise_for_status()
        
        tokens = response.json()
        
        # Save tokens to config
        config = load_config()
        if "ebay" not in config:
            config["ebay"] = {}
        
        # Save both access (short-lived 2 hours) and refresh (long-lived 1.5 years) tokens
        config["ebay"]["access_token"] = tokens.get("access_token")
        config["ebay"]["refresh_token"] = tokens.get("refresh_token")
        
        save_config(config)
        return True, "Successfully acquired and saved tokens."
        
    except requests.exceptions.RequestException as e:
        error_msg = str(e)
        if e.response is not None:
            error_msg += f" - Response: {e.response.text}"
        logging.error(f"Failed to exchange code: {error_msg}")
        return False, error_msg

def refresh_access_token():
    """Uses the refresh token to get a fresh access token without user prompt"""
    config = load_config()
    client_id = config.get("ebay", {}).get("client_id")
    client_secret = config.get("ebay", {}).get("client_secret")
    refresh_token = config.get("ebay", {}).get("refresh_token")
    
    if not all([client_id, client_secret, refresh_token]):
        return False, "Missing required credentials for token refresh."

    token_url = "https://api.ebay.com/identity/v1/oauth2/token"
    
    credentials = f"{client_id}:{client_secret}"
    encoded_credentials = base64.b64encode(credentials.encode()).decode()
    
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Authorization": f"Basic {encoded_credentials}"
    }
    
    payload = {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        # Required specific scope to specify what we are asking a new token for
        "scope": "https://api.ebay.com/oauth/api_scope" 
    }
    
    try:
        response = requests.post(token_url, headers=headers, data=payload)
        response.raise_for_status()
        
        tokens = response.json()
        config["ebay"]["access_token"] = tokens.get("access_token")
        save_config(config)
        return True, "Token refreshed successfully."
        
    except requests.exceptions.RequestException as e:
        logging.error(f"Failed to refresh token: {e}")
        return False, str(e)
