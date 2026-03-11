import customtkinter as ctk
import sys
import os

# Adjust import path to find core.config
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from core.config import load_config, save_config
    from core.ebay_api.auth import get_oauth_url, exchange_code_for_token
except ImportError as e:
    print(f"Warning: Could not import core module. {e}")
    load_config = lambda: {"ebay": {"client_id": "", "client_secret": "", "ru_name": ""}}
    save_config = lambda x: True
    get_oauth_url = lambda a, b: ""
    exchange_code_for_token = lambda a, b, c, d: (False, "API module not found")

import webbrowser
import urllib.parse

class AuthView(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        
        self.config = load_config()

        # Create scrollable frame to hold all content
        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.grid(row=0, column=0, sticky="nsew")
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Title
        self.title_label = ctk.CTkLabel(self.scroll_frame, text="eBay API Setup", font=ctk.CTkFont(size=24, weight="bold"))
        self.title_label.grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 30), sticky="w")

        # Instruction text
        self.instr_label = ctk.CTkLabel(self.scroll_frame, text="Please enter your eBay Developer Application keys to authenticate and retrieve access tokens.", wraplength=500, justify="left")
        self.instr_label.grid(row=1, column=0, columnspan=2, padx=20, pady=(0, 20), sticky="w")

        # Form fields
        self.client_id_label = ctk.CTkLabel(self.scroll_frame, text="App ID (Client ID):")
        self.client_id_label.grid(row=2, column=0, padx=20, pady=10, sticky="w")
        self.client_id_entry = ctk.CTkEntry(self.scroll_frame, width=400)
        self.client_id_entry.grid(row=2, column=1, padx=20, pady=10, sticky="we")

        self.client_secret_label = ctk.CTkLabel(self.scroll_frame, text="Cert ID (Client Secret):")
        self.client_secret_label.grid(row=3, column=0, padx=20, pady=10, sticky="w")
        self.client_secret_entry = ctk.CTkEntry(self.scroll_frame, width=400, show="*")
        self.client_secret_entry.grid(row=3, column=1, padx=20, pady=10, sticky="we")

        self.runame_label = ctk.CTkLabel(self.scroll_frame, text="RuName:")
        self.runame_label.grid(row=4, column=0, padx=20, pady=10, sticky="w")
        self.runame_entry = ctk.CTkEntry(self.scroll_frame, width=400)
        self.runame_entry.grid(row=4, column=1, padx=20, pady=10, sticky="we")

        # Pre-fill data
        self.populate_fields()

        # Save Button
        self.save_btn = ctk.CTkButton(self.scroll_frame, text="Save Credentials", command=self.save_credentials)
        self.save_btn.grid(row=5, column=0, columnspan=2, padx=20, pady=(10, 10))

        # Status Label
        self.status_label = ctk.CTkLabel(self.scroll_frame, text="", text_color="green")
        self.status_label.grid(row=6, column=0, columnspan=2, padx=20, pady=5)
        
        # --- OAuth Flow Section ---
        self.separator = ctk.CTkFrame(self.scroll_frame, height=2, fg_color="gray30")
        self.separator.grid(row=7, column=0, columnspan=2, padx=20, pady=20, sticky="we")

        self.oauth_instr = ctk.CTkLabel(self.scroll_frame, text="Step 2: Authenticate with eBay. Click the button below to open eBay in your browser, log in, and grant access. After redirecting, copy the FULL URL from your browser's address bar and paste it below.", wraplength=500, justify="left")
        self.oauth_instr.grid(row=8, column=0, columnspan=2, padx=20, pady=(0, 10), sticky="w")
        
        # Get Auth Code Button
        self.get_code_btn = ctk.CTkButton(self.scroll_frame, text="Open eBay Login & Get Code", command=self.open_ebay_auth, fg_color="#3484F0", hover_color="#1f538d")
        self.get_code_btn.grid(row=9, column=0, columnspan=2, padx=20, pady=(0, 20))

        # Auth Code/URL Input
        self.code_label = ctk.CTkLabel(self.scroll_frame, text="Paste Redirected URL:")
        self.code_label.grid(row=10, column=0, padx=20, pady=10, sticky="w")
        self.code_entry = ctk.CTkEntry(self.scroll_frame, width=400, placeholder_text="e.g. https://your-domain.com/?code=v^1.1#i^1...")
        self.code_entry.grid(row=10, column=1, padx=20, pady=10, sticky="we")
        
        # Exchange Token Button
        self.exchange_btn = ctk.CTkButton(self.scroll_frame, text="Exchange for Secure Token", command=self.exchange_token, fg_color="green", hover_color="darkgreen")
        self.exchange_btn.grid(row=11, column=0, columnspan=2, padx=20, pady=20)
        
        # OAuth Status Label
        self.oauth_status_label = ctk.CTkLabel(self.scroll_frame, text="", text_color="green")
        self.oauth_status_label.grid(row=12, column=0, columnspan=2, padx=20, pady=5)

        # Configure columns to make entry fields stretch inside scroll frame
        self.scroll_frame.grid_columnconfigure(1, weight=1)
        
        self.after(200, self._apply_linux_scroll_fix)

    def _bind_scroll_recursive(self, widget):
        if not hasattr(self.scroll_frame, "_parent_canvas"):
            return
        widget.bind("<Button-4>", lambda e: self.scroll_frame._parent_canvas.yview_scroll(-1, "units"), add="+")
        widget.bind("<Button-5>", lambda e: self.scroll_frame._parent_canvas.yview_scroll(1, "units"), add="+")
        for child in widget.winfo_children():
            self._bind_scroll_recursive(child)

    def _apply_linux_scroll_fix(self):
        self._bind_scroll_recursive(self.scroll_frame)

    def populate_fields(self):
        ebay_cfg = self.config.get("ebay", {})
        if ebay_cfg.get("client_id"):
            self.client_id_entry.insert(0, ebay_cfg.get("client_id"))
        if ebay_cfg.get("client_secret"):
            self.client_secret_entry.insert(0, ebay_cfg.get("client_secret"))
        if ebay_cfg.get("ru_name"):
            self.runame_entry.insert(0, ebay_cfg.get("ru_name"))

    def save_credentials(self):
        client_id = self.client_id_entry.get().strip()
        client_secret = self.client_secret_entry.get().strip()
        ru_name = self.runame_entry.get().strip()
        
        if not client_id or not client_secret or not ru_name:
            self.status_label.configure(text="Please fill in all fields.", text_color="red")
            return

        self.config["ebay"]["client_id"] = client_id
        self.config["ebay"]["client_secret"] = client_secret
        self.config["ebay"]["ru_name"] = ru_name
        
        success = save_config(self.config)
        if success:
            self.status_label.configure(text="Credentials saved successfully!", text_color="green")
            # Clear password field for security after saving
            self.client_secret_entry.delete(0, 'end')
            self.client_secret_entry.insert(0, client_secret) 
        else:
            self.status_label.configure(text="Failed to save credentials.", text_color="red")
            
    def open_ebay_auth(self):
        client_id = self.client_id_entry.get().strip()
        ru_name = self.runame_entry.get().strip()
        
        if not client_id or not ru_name:
            self.oauth_status_label.configure(text="App ID and RuName are required first. Please save credentials.", text_color="red")
            return
            
        url = get_oauth_url(client_id, ru_name)
        webbrowser.open(url)
        self.oauth_status_label.configure(text="Browser opened. Please grant access and paste the URL below.", text_color="orange")

    def exchange_token(self):
        client_id = self.client_id_entry.get().strip()
        client_secret = self.client_secret_entry.get().strip()
        ru_name = self.runame_entry.get().strip()
        pasted_url = self.code_entry.get().strip()
        
        if not pasted_url:
            self.oauth_status_label.configure(text="Please paste the redirected URL containing the code.", text_color="red")
            return
            
        if not client_id or not client_secret or not ru_name:
            self.oauth_status_label.configure(text="API Credentials are missing. Please save them first.", text_color="red")
            return
            
        # Extract code from URL if user pasted the whole URL instead of just the code
        auth_code = pasted_url
        if "code=" in pasted_url:
            parsed = urllib.parse.urlparse(pasted_url)
            params = urllib.parse.parse_qs(parsed.query)
            if 'code' in params:
                auth_code = params['code'][0]
        
        self.exchange_btn.configure(state="disabled")
        self.oauth_status_label.configure(text="Exchanging code for token...", text_color="orange")
        self.update() # force UI update
        
        success, message = exchange_code_for_token(client_id, client_secret, ru_name, auth_code)
        
        self.exchange_btn.configure(state="normal")
        if success:
            self.oauth_status_label.configure(text="Success! Account is authenticated and ready to Auto-Post.", text_color="green")
            self.code_entry.delete(0, 'end')
        else:
            self.oauth_status_label.configure(text=f"Authentication Failed: {message}", text_color="red")
