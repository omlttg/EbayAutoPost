import requests
from bs4 import BeautifulSoup
import json
import logging
import re
import pandas as pd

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
            logging.error(f"Error fetching URL {self.url}: {e}")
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
        
        # 1. Try to find JSON-LD structured data (Schema.org Product)
        json_ld_scripts = soup.find_all('script', type='application/ld+json')
        for script in json_ld_scripts:
            if not script.string:
                continue
            try:
                data = json.loads(script.string)
                # Sometimes JSON-LD is an array, sometimes an object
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
                        
                        # Extract Image
                        image = item.get('image')
                        if isinstance(image, list) and len(image) > 0:
                            product_data['Main Picture (PicURL)'] = image[0]
                        elif isinstance(image, str):
                            product_data['Main Picture (PicURL)'] = image
                        elif isinstance(image, dict) and 'url' in image:
                            product_data['Main Picture (PicURL)'] = image['url']
                            
                        # Extract Brand
                        brand = item.get('brand')
                        if isinstance(brand, dict) and 'name' in brand:
                            product_data['Brand'] = brand['name']
                        elif isinstance(brand, str):
                            product_data['Brand'] = brand
                            
                        # Extract Price
                        offers = item.get('offers')
                        if isinstance(offers, dict):
                            product_data['Price'] = offers.get('price', "0.0")
                        elif isinstance(offers, list) and len(offers) > 0:
                            product_data['Price'] = offers[0].get('price', "0.0")
                        
                        return product_data # Exit early if we found rich data
            except json.JSONDecodeError:
                continue
                
        # 2. Fallback to Open Graph/Meta Tags if JSON-LD wasn't fully successful
        if not product_data['Title']:
            og_title = soup.find('meta', property='og:title')
            product_data['Title'] = og_title['content'] if og_title else soup.title.string.strip() if soup.title else ""
            
        if not product_data['Description']:
            og_desc = soup.find('meta', property='og:description')
            meta_desc = soup.find('meta', attrs={'name': 'description'})
            product_data['Description'] = og_desc['content'] if og_desc else (meta_desc['content'] if meta_desc else "")
            
        if not product_data['Main Picture (PicURL)']:
            og_img = soup.find('meta', property='og:image')
            product_data['Main Picture (PicURL)'] = og_img['content'] if og_img else ""
            
        if not product_data['Price'] or product_data['Price'] == "0.0":
            # Very basic regex scraping for price as last resort (highly unreliable across different themes)
            price_elem = soup.find(string=re.compile(r'\$\d+\.\d{2}'))
            if price_elem:
                match = re.search(r'\$(\d+\.\d{2})', price_elem.string)
                if match:
                    product_data['Price'] = match.group(1)
                    
        return product_data

def scrape_urls(urls):
    """
    Takes a list of URLs, scrapes them, and returns a Pandas DataFrame.
    """
    results = []
    for url in urls:
        url = url.strip()
        if not url:
            continue
            
        logging.info(f"Scraping URL: {url}")
        
        # Currently defaults to Generic scraper. 
        # In a real app, you'd route to specific scrapers (e.g., if "amazon.com" in url: scraper = AmazonScraper(url))
        scraper = GenericEcommerceScraper(url)
        html = scraper.fetch_page()
        
        if html:
            data = scraper.parse(html)
            results.append(data)
        else:
            # Append empty/failed row so the user knows this URL failed
            results.append({
                "URL": url,
                "Title": "[FAILED TO SCRAPE]",
                "Description": "",
                "Price": "0",
                "Main Picture (PicURL)": "",
                "Brand": ""
            })
            
    return pd.DataFrame(results)
