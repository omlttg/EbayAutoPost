import sys
import os

# Add the src directory to system path to resolve imports correctly
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from core.scraper import scrape_urls

# Test with a few random product links
urls_to_test = [
    # Mocking standard Shopify/WooCommerce structures which usually have solid OG tags
    "https://www.allbirds.com/products/mens-tree-runners-hazy-indigo",
]

print(f"Scraping {len(urls_to_test)} URLs...")
df = scrape_urls(urls_to_test)
print("\n--- Scraped DataFrame Output ---")
print(df.to_string())
