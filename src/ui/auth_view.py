import customtkinter as ctk
import sys
import os

# Adjust import path to find core.config
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from core.config import load_config, save_config
except ImportError as e:
    print(f"Warning: Could not import core module. {e}")
    load_config = lambda: {"ebay": {"client_id": "", "client_secret": "", "ru_name": ""}}
    save_config = lambda x: True

class AuthView(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        
        self.config = load_config()

        # Title
        self.title_label = ctk.CTkLabel(self, text="eBay API Setup", font=ctk.CTkFont(size=24, weight="bold"))
        self.title_label.grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 30), sticky="w")

        # Instruction text
        self.instr_label = ctk.CTkLabel(self, text="Please enter your eBay Developer Application keys to authenticate and retrieve access tokens.", wraplength=500, justify="left")
        self.instr_label.grid(row=1, column=0, columnspan=2, padx=20, pady=(0, 20), sticky="w")

        # Form fields
        self.client_id_label = ctk.CTkLabel(self, text="App ID (Client ID):")
        self.client_id_label.grid(row=2, column=0, padx=20, pady=10, sticky="w")
        self.client_id_entry = ctk.CTkEntry(self, width=400)
        self.client_id_entry.grid(row=2, column=1, padx=20, pady=10, sticky="we")

        self.client_secret_label = ctk.CTkLabel(self, text="Cert ID (Client Secret):")
        self.client_secret_label.grid(row=3, column=0, padx=20, pady=10, sticky="w")
        self.client_secret_entry = ctk.CTkEntry(self, width=400, show="*")
        self.client_secret_entry.grid(row=3, column=1, padx=20, pady=10, sticky="we")

        self.runame_label = ctk.CTkLabel(self, text="RuName:")
        self.runame_label.grid(row=4, column=0, padx=20, pady=10, sticky="w")
        self.runame_entry = ctk.CTkEntry(self, width=400)
        self.runame_entry.grid(row=4, column=1, padx=20, pady=10, sticky="we")

        # Pre-fill data
        self.populate_fields()

        # Save Button
        self.save_btn = ctk.CTkButton(self, text="Save Credentials", command=self.save_credentials)
        self.save_btn.grid(row=5, column=0, columnspan=2, padx=20, pady=(30, 10))

        # Status Label
        self.status_label = ctk.CTkLabel(self, text="", text_color="green")
        self.status_label.grid(row=6, column=0, columnspan=2, padx=20, pady=10)

        # Configure columns to make entry fields stretch
        self.grid_columnconfigure(1, weight=1)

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
