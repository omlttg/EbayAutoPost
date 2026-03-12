import requests
from bs4 import BeautifulSoup
import json
import re
import pandas as pd
from core.config import get_logger

logger = get_logger(__name__)

class BaseScraper:
    """Base class for all website scrapers."""
    
    def __init__(self, url):
        self.url = url
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
        }
        self.session = requests.Session()
        
    def fetch_page(self):
        try:
            response = self.session.get(self.url, headers=self.headers, timeout=10)
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching URL {self.url}: {e}")
            return None

    def parse(self, html):
        """Override this in subclasses for specific website logic."""
        raise NotImplementedError("Subclasses must implement parse()")

class GenericEcommerceScraper(BaseScraper):
    """
    Attempts to extract product data from standard meta tags (Open Graph, Twitter) 
    and Schema.org JSON-LD commonly used by Shopify/WooCommerce and generic stores.
    """
    def parse(self, html):
        soup = BeautifulSoup(html, 'lxml')
        product_data = {
            "Title": "",
            "Description": "",
            "Price": "0.0",
            "Main Picture (PicURL)": "",
            "Brand": "",
            "URL": self.url
        }
        
        # 1. Try JSON-LD structured data first
        if self._extract_from_json_ld(soup, product_data):
            return product_data
            
        # 2. Fallback to Meta Tags
        self._extract_from_meta_tags(soup, product_data)
        
        return product_data
        
    def _extract_from_json_ld(self, soup, product_data):
        json_ld_scripts = soup.find_all('script', type='application/ld+json')
        for script in json_ld_scripts:
            if not script.string:
                continue
            try:
                data = json.loads(script.string)
                items = []
                if isinstance(data, list):
                    items = data
                elif isinstance(data, dict) and '@graph' in data:
                    items = data['@graph']
                else:
                    items = [data]
                    
                for item in items:
                    if item.get('@type') in ['Product', 'IndividualProduct']:
                        if item.get('name'): product_data['Title'] = item['name']
                        if item.get('description'): product_data['Description'] = item['description']
                        
                        image = item.get('image')
                        if isinstance(image, list) and len(image) > 0:
                            product_data['Main Picture (PicURL)'] = image[0]
                        elif isinstance(image, str):
                            product_data['Main Picture (PicURL)'] = image
                        elif isinstance(image, dict) and 'url' in image:
                            product_data['Main Picture (PicURL)'] = image['url']
                            
                        brand = item.get('brand')
                        if isinstance(brand, dict) and 'name' in brand:
                            product_data['Brand'] = brand['name']
                        elif isinstance(brand, str):
                            product_data['Brand'] = brand
                            
                        offers = item.get('offers')
                        if isinstance(offers, dict):
                            product_data['Price'] = offers.get('price', "0.0")
                        elif isinstance(offers, list) and len(offers) > 0:
                            product_data['Price'] = offers[0].get('price', "0.0")
                        
                        return True
            except json.JSONDecodeError:
                continue
        return False
        
    def _extract_from_meta_tags(self, soup, product_data):
        if not product_data['Title']:
            og_title = soup.find('meta', property='og:title')
            product_data['Title'] = og_title['content'] if og_title else (soup.title.string.strip() if soup.title and soup.title.string else "")
            
        if not product_data['Description']:
            og_desc = soup.find('meta', property='og:description')
            meta_desc = soup.find('meta', attrs={'name': 'description'})
            product_data['Description'] = og_desc['content'] if og_desc else (meta_desc['content'] if meta_desc else "")
            
        if not product_data['Main Picture (PicURL)']:
            og_img = soup.find('meta', property='og:image')
            product_data['Main Picture (PicURL)'] = og_img['content'] if og_img else ""
            
        if not product_data['Price'] or product_data['Price'] == "0.0":
            price_elem = soup.find(string=re.compile(r'\$\d+\.\d{2}'))
            if price_elem:
                match = re.search(r'\$(\d+\.\d{2})', price_elem.string)
                if match:
                    product_data['Price'] = match.group(1)

from concurrent.futures import ThreadPoolExecutor, as_completed

def scrape_urls(urls, max_workers=5):
    """
    Takes a list of URLs, scrapes them in parallel using multi-threading,
    and returns a Pandas DataFrame.
    """
    results = []
    
    def _scrape_single(url):
        url = url.strip()
        if not url:
            return None
            
        logger.info(f"Scraping URL: {url}")
        scraper = GenericEcommerceScraper(url)
        html = scraper.fetch_page()
        
        if html:
            return scraper.parse(html)
        else:
            return {
                "URL": url,
                "Title": "[FAILED TO SCRAPE]",
                "Description": "",
                "Price": "0",
                "Main Picture (PicURL)": "",
                "Brand": ""
            }

    # Parallel execution
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_url = {executor.submit(_scrape_single, url): url for url in urls if url.strip()}
        
        for future in as_completed(future_to_url):
            data = future.result()
            if data:
                results.append(data)
            
    return pd.DataFrame(results)
