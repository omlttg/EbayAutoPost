import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, ttk
import pandas as pd
import threading
from core.scraper import scrape_urls

from core.config import get_logger

logger = get_logger(__name__)

class ImportView(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        
        self.df = None

        self._build_header()
        self._build_tabs()
        self._build_action_bar()
        self._build_data_preview()

    def _build_header(self):
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 10), sticky="ew")
        self.header_frame.grid_columnconfigure(0, weight=1)

        self.title_label = ctk.CTkLabel(self.header_frame, text="Bulk CSV Import", font=ctk.CTkFont(size=24, weight="bold"))
        self.title_label.grid(row=0, column=0, sticky="w")
        
        self.template_btn = ctk.CTkButton(self.header_frame, text="Download Template (CSV)", command=self.download_template, width=200, fg_color="transparent", border_width=1, text_color=("gray10", "#DCE4EE"))
        self.template_btn.grid(row=0, column=1, sticky="e")

        self.instr_label = ctk.CTkLabel(self, text="Upload an Excel or CSV file containing your product catalog. The required columns are typically Title, Description, Price, Image URLs, and Category ID.", wraplength=600, justify="left")
        self.instr_label.grid(row=1, column=0, columnspan=2, padx=20, pady=(0, 20), sticky="w")

    def _build_tabs(self):
        self.tabview = ctk.CTkTabview(self, height=150)
        self.tabview.grid(row=2, column=0, columnspan=2, padx=20, pady=10, sticky="we")
        
        self.tab_local = self.tabview.add("Upload Local File")
        self.tab_url = self.tabview.add("Google Sheets URL")
        self.tab_scrape = self.tabview.add("Scrape Web URLs")
        
        # --- Tab 1: Local File ---
        self.tab_local.grid_columnconfigure(0, weight=1)
        self.file_path_var = ctk.StringVar(value="No file selected...")
        self.file_entry = ctk.CTkEntry(self.tab_local, textvariable=self.file_path_var, state="readonly")
        self.file_entry.grid(row=0, column=0, padx=(10, 5), pady=10, sticky="we")

        self.browse_btn = ctk.CTkButton(self.tab_local, text="Browse File", command=self.browse_file, width=150)
        self.browse_btn.grid(row=0, column=1, padx=(5, 10), pady=10, sticky="w")
        
        # --- Tab 2: Google Sheets URL ---
        self.tab_url.grid_columnconfigure(0, weight=1)
        self.url_var = ctk.StringVar(value="")
        self.url_entry = ctk.CTkEntry(self.tab_url, textvariable=self.url_var, placeholder_text="Paste public Google Sheets URL here...")
        self.url_entry.grid(row=0, column=0, padx=(10, 5), pady=10, sticky="we")
        
        # --- Tab 3: Web Scraping ---
        self.tab_scrape.grid_columnconfigure(0, weight=1)
        self.tab_scrape.grid_rowconfigure(1, weight=1)
        self.scrape_instr = ctk.CTkLabel(self.tab_scrape, text="Paste product URLs to scrape (one URL per line):", text_color="gray")
        self.scrape_instr.grid(row=0, column=0, padx=10, pady=(5, 0), sticky="w")
        
        self.urls_textbox = ctk.CTkTextbox(self.tab_scrape, height=80)
        self.urls_textbox.grid(row=1, column=0, padx=10, pady=(5, 10), sticky="we")

    def _build_action_bar(self):
        self.status_label = ctk.CTkLabel(self, text="Ready", text_color="gray")
        self.status_label.grid(row=3, column=0, padx=20, pady=5, sticky="w")

        self.load_btn = ctk.CTkButton(self, text="Load Data", command=self.load_data, fg_color="green", hover_color="darkgreen")
        self.load_btn.grid(row=3, column=1, padx=20, pady=5, sticky="e")

    def _build_data_preview(self):
        self.preview_frame = ctk.CTkFrame(self)
        self.preview_frame.grid(row=4, column=0, columnspan=2, padx=20, pady=20, sticky="nsew")
        
        self.grid_rowconfigure(4, weight=1)
        self.grid_columnconfigure(0, weight=1)

        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", 
                        background="#2b2b2b",
                        foreground="white",
                        rowheight=25,
                        fieldbackground="#2b2b2b",
                        borderwidth=0)
        style.map('Treeview', background=[('selected', '#1f538d')])
        style.configure("Treeview.Heading",
                        background="#565b5e",
                        foreground="white",
                        relief="flat")
        style.map("Treeview.Heading", background=[('active', '#3484F0')])

        self.tree = ttk.Treeview(self.preview_frame, selectmode="browse")
        
        vsb = ttk.Scrollbar(self.preview_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(self.preview_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        self.preview_frame.grid_rowconfigure(0, weight=1)
        self.preview_frame.grid_columnconfigure(0, weight=1)

    def browse_file(self):
        filetypes = (
            ('CSV files', '*.csv'),
            ('Excel files', '*.xlsx *.xls'),
            ('All files', '*.*')
        )
        filepath = filedialog.askopenfilename(title="Open File", initialdir="/", filetypes=filetypes)
        if filepath:
            self.file_path_var.set(filepath)
            self.status_label.configure(text="File selected. Click 'Load Data' to preview.", text_color="white")

    def download_template(self):
        # Default columns eBay typical requires/uses
        columns = [
            "Action", "Category", "Title", "Description", "Condition", 
            "PicURL", "Quantity", "Format", "StartPrice", "BuyItNowPrice", 
            "Duration", "Location", "ShippingProfileName", "ReturnProfileName", 
            "PaymentProfileName", "Brand", "MPN", "Type"
        ]
        
        # First row shows instructions/dummy data
        sample_data = [[
            "Add", "112529", "Sample Product Title", "<p>Sample HTML Description</p>", "New",
            "http://example.com/pic1.jpg", "10", "FixedPrice", "19.99", "",
            "GTC", "New York, NY", "Default", "Default", "Default",
            "Apple", "A1234", "Smartphone"
        ]]
        
        template_df = pd.DataFrame(sample_data, columns=columns)
        
        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile="ebay_listing_template.csv",
            title="Save Template As",
            filetypes=(("CSV files", "*.csv"), ("All files", "*.*"))
        )
        
        if filepath:
            try:
                template_df.to_csv(filepath, index=False)
                self.status_label.configure(text=f"Template saved to {filepath}", text_color="green")
            except Exception as e:
                self.status_label.configure(text=f"Failed to save template: {str(e)}", text_color="red")

    def _convert_gdrive_url(self, url):
        """Convert Google Sheets viewing URL to CSV export URL"""
        if "docs.google.com/spreadsheets" in url:
            # Extract the ID
            import re
            match = re.search(r'/d/([a-zA-Z0-9-_]+)', url)
            if match:
                sheet_id = match.group(1)
                return f"https://docs.google.com/spreadsheet/ccc?key={sheet_id}&output=csv"
        return url

    def load_data(self):
        active_tab = self.tabview.get()
        source = None
        is_url = False
        is_scrape = False
        
        if active_tab == "Upload Local File":
            source = self.file_path_var.get()
            if not source or source == "No file selected...":
                self.status_label.configure(text="Please select a file first.", text_color="red")
                return
        elif active_tab == "Google Sheets URL":
            source = self.url_var.get().strip()
            if not source:
                self.status_label.configure(text="Please enter a valid Google Sheets URL.", text_color="red")
                return
            is_url = True
        elif active_tab == "Scrape Web URLs":
            source = self.urls_textbox.get("1.0", "end-1c").strip()
            if not source:
                self.status_label.configure(text="Please enter at least one URL to scrape.", text_color="red")
                return
            is_scrape = True

        self.load_btn.configure(state="disabled")
        status_msg = "Loading data..."
        if is_scrape: status_msg = "Scraping websites... this may take a moment."
        self.status_label.configure(text=status_msg, text_color="orange")
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = ()

        # Run loading in separate thread to prevent UI freezing
        threading.Thread(target=self._read_data_thread, args=(source, is_url, is_scrape), daemon=True).start()

    def _read_data_thread(self, source, is_url, is_scrape):
        try:
            if is_scrape:
                urls = [u for u in source.split('\n') if u.strip()]
                self.df = scrape_urls(urls)
            elif is_url:
                export_url = self._convert_gdrive_url(source)
                self.df = pd.read_csv(export_url)
            else:
                if source.endswith('.csv'):
                    self.df = pd.read_csv(source)
                else:
                    # Explicitly use openpyxl for Excel files
                    self.df = pd.read_excel(source, engine='openpyxl')
            
            # Fill NaN values for cleaner UI
            self.df = self.df.fillna("")
            
            logger.info(f"Successfully loaded {len(self.df)} rows of data.")
            # Update UI from main thread
            self.after(0, self._render_table)
        except Exception as e:
            logger.exception("Failed to read data into Pandas DataFrame.")
            self.after(0, lambda: self.status_label.configure(text=f"Error reading file. Check logs.", text_color="red"))
            self.after(0, lambda: self.load_btn.configure(state="normal"))

    def _render_table(self):
        if self.df is None or self.df.empty:
            self.status_label.configure(text="File is empty.", text_color="red")
            self.load_btn.configure(state="normal")
            return

        columns = list(self.df.columns)
        self.tree["columns"] = columns
        self.tree["show"] = "headings"
        
        # Save to shared state on the main App instance so ProductsView can access it
        # self.master = main_content_frame, self.master.master = App
        if hasattr(self.master.master, "shared_data"):
            self.master.master.shared_data["df"] = self.df
            self.master.master.shared_data["columns"] = columns

        # Calculate appropriate width for each column based on content and header
        for col in columns:
            self.tree.heading(col, text=col, anchor="w")
            
            # Find max length of data in this column (checking first 100 rows for performance)
            sample_data = self.df[col].head(100).astype(str)
            max_data_len = sample_data.map(len).max() if not sample_data.empty else 0
            
            # Compare with header length
            header_len = len(str(col))
            max_len = max(header_len, max_data_len)
            
            # Calculate pixel width (approximate 8-10 pixels per character + padding)
            # Min width 100px, Max width 400px to prevent extremely wide columns
            calculated_width = max(100, min(400, (max_len * 8) + 20))
            
            self.tree.column(col, width=calculated_width, minwidth=100, anchor="w")

        # Insert subset of rows for preview (e.g., first 100 rows)
        preview_df = self.df.head(100)
        for _, row in preview_df.iterrows():
            self.tree.insert("", "end", values=list(row))

        total_rows = len(self.df)
        msg_suffix = " (Showing first 100 rows only)" if total_rows > 100 else ""
        self.status_label.configure(text=f"Successfully loaded {total_rows} products.{msg_suffix}", text_color="green")
        self.load_btn.configure(state="normal")
