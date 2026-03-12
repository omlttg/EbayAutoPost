# eBay AutoPost Desktop Automation 🚀

A professional, high-performance Desktop application designed to automate the eBay listing process. Whether you are a large-scale reseller or a developer, this tool simplifies your workflow using the Power of eBay Inventory API and Async Scraping.

---

## 📥 1. Quick Start (For Non-Technical Users)
The easiest way to use the app without installing Python or using the command line.

### 🖼️ Windows Users
1.  Go to the **[Releases](https://github.com/your-repo/EbayAutoPost/releases)** page.
2.  Download the latest `EbayAutoPost-Windows.zip`.
3.  **Extract the ZIP** to a folder of your choice.
4.  Double-click **`EbayAutoPost.exe`** to start.

### 🐧 Linux & 🍎 macOS Users
1.  Go to the **[Releases](https://github.com/your-repo/EbayAutoPost/releases)** page.
2.  Download the latest `EbayAutoPost-Linux` or `EbayAutoPost-macOS` binary.
3.  Make it executable: Open terminal in the folder and run `chmod +x EbayAutoPost-Linux` (or macOS).
4.  Run it: `./EbayAutoPost-Linux`.

---

## 🛠 2. Installation from Source (For Developers)
If you want to run the code directly and contribute.

### 🪄 Standard: One-Click Setup
We provide bootstrap scripts to automate the environment setup for you.

*   **🪟 Windows**: 
    1. Clone/Download the source code.
    2. Right-click `setup_windows.ps1` and select **"Run with PowerShell"**.
    3. Once finished, run `.\venv\Scripts\activate` and `python src/main.py`.
    
*   **🐧 Linux / 🍎 macOS**:
    1. Clone/Download the source code.
    2. Run `bash setup_linux.sh` in your terminal.
    3. Once finished, run `source venv/bin/activate` and `python3 src/main.py`.

### ⌨️ Manual: Terminal Setup
| Step | Windows (CMD/PowerShell) | Linux / macOS |
| :--- | :--- | :--- |
| **1. Clone** | `git clone https://github.com/...` | `git clone https://github.com/...` |
| **2. Venv** | `python -m venv venv` | `python3 -m venv venv` |
| **3. Activate** | `.\venv\Scripts\activate` | `source venv/bin/activate` |
| **4. Install** | `pip install -r requirements.txt` | `pip install -r requirements.txt` |
| **5. Run** | `python src/main.py` | `python3 src/main.py` |

---

## 🚀 3. How to Use (Step-by-Step)

### Step 1: Account Connection
1.  Open the **Accounts & API** tab.
2.  Enter your `Client ID` and `Client Secret` from the [eBay Developer Portal](https://developer.ebay.com/my/keys).
3.  Click **Get Token**. A browser window will open for you to log in to your eBay Seller account.
4.  Once authorized, your token will be saved automatically.

### Step 2: Configure Policies
1.  Go to the **Settings** tab.
2.  Fetch or enter your **Payment**, **Return**, and **Fulfillment** Profile IDs.
3.  Set your **Markup Percentage** (e.g., `15` adds 15% profit to the scraped price).

### Step 3: Load Products
*   **Method A (CSV)**: Import your file in the **Import Products** tab.
*   **Method B (Scraper)**: Paste URLs (Shopify, WooCommerce, etc.) in the Scraping box. Click **Start Scraping**. The app uses multi-threading to fetch data in seconds!

### Step 4: Validate & Post
1.  Go to the **Products** tab.
2.  Map your CSV columns to eBay fields using the dropdowns.
3.  Click **Validate Data**. The app will check for title length (limit 80) and price errors.
4.  Click **Start Auto-Posting**. Sit back and watch your listings go live!

---

## ✨ Advanced Features
*   **⚡ Hyper-Speed Posting**: Uses persistent connection pooling to speed up API calls.
*   **🖼️ Parallel Image Upload**: Gallery images are uploaded in parallel to eBay servers.
*   **🛡️ Data Guard**: Pre-flight checks prevent common listing errors and account warnings.

---

## ☎️ Support & Customization
Need a custom feature? Having trouble setting up?
*   **WhatsApp**: [+84 85 338 8828](https://wa.me/84853388828)
*   **Website**: [YourWebsite.com](https://yourwebsite.com)

## 📄 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
