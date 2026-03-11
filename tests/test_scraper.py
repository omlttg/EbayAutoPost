import pytest
import pandas as pd
from core.scraper import GenericEcommerceScraper, scrape_urls

# Mock HTML payload representing JSON-LD Structure
MOCK_HTML_JSON_LD = """
<html>
    <head>
        <script type="application/ld+json">
        {
          "@context": "https://schema.org/",
          "@type": "Product",
          "name": "Super Fast Running Shoes",
          "image": [
            "https://example.com/photos/1x1/photo.jpg"
           ],
          "description": "The best running shoes for marathoners.",
          "brand": {
            "@type": "Brand",
            "name": "ACME"
          },
          "offers": {
            "@type": "Offer",
            "priceCurrency": "USD",
            "price": "199.99"
          }
        }
        </script>
    </head>
    <body></body>
</html>
"""

# Mock HTML representing standard Open Graph tags and regex fallback for price
MOCK_HTML_OG = """
<html>
    <head>
        <meta property="og:title" content="Casual T-Shirt" />
        <meta property="og:description" content="A very comfortable cotton shirt." />
        <meta property="og:image" content="https://example.com/shirt.jpg" />
    </head>
    <body>
        <div class="product-price">Only $24.50 today!</div>
    </body>
</html>
"""

def test_scraper_json_ld_parsing():
    scraper = GenericEcommerceScraper("http://mock.url")
    data = scraper.parse(MOCK_HTML_JSON_LD)
    
    assert data["Title"] == "Super Fast Running Shoes"
    assert data["Description"] == "The best running shoes for marathoners."
    assert data["Price"] == "199.99"
    assert data["Main Picture (PicURL)"] == "https://example.com/photos/1x1/photo.jpg"
    assert data["Brand"] == "ACME"

def test_scraper_og_parsing():
    scraper = GenericEcommerceScraper("http://mock.url")
    data = scraper.parse(MOCK_HTML_OG)
    
    assert data["Title"] == "Casual T-Shirt"
    assert data["Description"] == "A very comfortable cotton shirt."
    assert data["Price"] == "24.50"
    assert data["Main Picture (PicURL)"] == "https://example.com/shirt.jpg"

def test_scrape_urls_function(mocker):
    # Mocking the session get method inside BaseScraper
    mock_response = mocker.Mock()
    mock_response.text = MOCK_HTML_JSON_LD
    mock_response.raise_for_status.return_value = None
    
    mocker.patch('requests.Session.get', return_value=mock_response)
    
    urls = ["http://fakeurl1.com", "http://fakeurl2.com"]
    df = scrape_urls(urls)
    
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 2
    assert df.iloc[0]["Title"] == "Super Fast Running Shoes"
    assert df.iloc[1]["Price"] == "199.99"
