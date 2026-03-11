import customtkinter as ctk
from core.config import load_config, save_config, get_logger

logger = get_logger(__name__)

class SettingsView(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        
        self._init_variables()
        self._build_header()
        self._init_scroll_frame()
        self._build_business_policies()
        self._build_listing_format()
        self._build_pricing_automation()
        self._build_action_buttons()
        
        self.after(200, self._apply_linux_scroll_fix)

    def _init_variables(self):
        self.config = load_config()
        self.listing_settings = self.config.get("listing_defaults", {})
        
        self.payment_var = ctk.StringVar(value=self.listing_settings.get("payment_profile", "Default"))
        self.return_var = ctk.StringVar(value=self.listing_settings.get("return_profile", "Default"))
        self.shipping_var = ctk.StringVar(value=self.listing_settings.get("shipping_profile", "Default"))
        
        self.format_var = ctk.StringVar(value=self.listing_settings.get("format", "FixedPriceItem"))
        self.duration_var = ctk.StringVar(value=self.listing_settings.get("duration", "GTC"))
        self.location_var = ctk.StringVar(value=self.listing_settings.get("location", "US"))
        self.dispatch_time_var = ctk.StringVar(value=str(self.listing_settings.get("dispatch_time_max", "3")))
        
        self.markup_var = ctk.StringVar(value=str(self.listing_settings.get("price_markup_percent", "0")))
        
        # Track the current row index globally for scrolling container
        self.current_row = 0

    def _build_header(self):
        self.title_label = ctk.CTkLabel(self, text="Listing Settings & Policies", font=ctk.CTkFont(size=24, weight="bold"))
        self.title_label.grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 10), sticky="w")

        instr_text = "Configure default rules for pricing, shipping, payments, and return policies. These settings will be applied to all bulk uploaded products if not explicitly provided in the CSV."
        self.instr_label = ctk.CTkLabel(self, text=instr_text, wraplength=600, justify="left")
        self.instr_label.grid(row=1, column=0, columnspan=2, padx=20, pady=(0, 20), sticky="w")
        
    def _init_scroll_frame(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.grid(row=2, column=0, columnspan=2, padx=20, pady=10, sticky="nsew")
        self.scroll_frame.grid_columnconfigure(1, weight=1)

    def _build_business_policies(self):
        self._add_header("Business Policies", self.current_row)
        self.current_row += 1
        
        self._add_input_row("Payment Profile Name:", self.payment_var, self.current_row)
        self.current_row += 1
        
        self._add_input_row("Return Profile Name:", self.return_var, self.current_row)
        self.current_row += 1
        
        self._add_input_row("Shipping Profile Name:", self.shipping_var, self.current_row)
        self.current_row += 1

    def _build_listing_format(self):
        self._add_header("Listing Format", self.current_row)
        self.current_row += 1
        
        self._add_dropdown_row("Listing Type:", self.format_var, ["FixedPriceItem", "Chinese"], self.current_row)
        self.current_row += 1
        
        self._add_dropdown_row("Duration:", self.duration_var, ["GTC", "Days_3", "Days_5", "Days_7", "Days_10", "Days_30"], self.current_row)
        self.current_row += 1
        
        self._add_input_row("Item Location (City/Country):", self.location_var, self.current_row)
        self.current_row += 1
        
        self._add_input_row("Dispatch Time Max (Days):", self.dispatch_time_var, self.current_row)
        self.current_row += 1

    def _build_pricing_automation(self):
        self._add_header("Pricing Automation", self.current_row)
        self.current_row += 1
        
        self._add_input_row("Price Markup (%):", self.markup_var, self.current_row, placeholder="e.g., 20 to add 20% to CSV price")
        self.current_row += 1

    def _build_action_buttons(self):
        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.grid(row=3, column=0, columnspan=2, padx=20, pady=20, sticky="ew")
        
        self.status_label = ctk.CTkLabel(self.btn_frame, text="", text_color="green")
        self.status_label.pack(side="left", padx=20, fill="x", expand=True)

        self.save_btn = ctk.CTkButton(self.btn_frame, text="Save Global Settings", command=self.save_settings, fg_color="green", hover_color="darkgreen", width=150)
        self.save_btn.pack(side="right", padx=10)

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

    def _add_header(self, text, row):
        header = ctk.CTkLabel(self.scroll_frame, text=text, font=ctk.CTkFont(size=16, weight="bold"), text_color="#3484F0")
        header.grid(row=row, column=0, columnspan=2, pady=(20, 10), sticky="w")

    def _add_input_row(self, label_text, str_var, row, placeholder=""):
        row_frame = ctk.CTkFrame(self.scroll_frame, fg_color="transparent")
        row_frame.grid(row=row, column=0, columnspan=2, pady=5, sticky="we")
        row_frame.grid_columnconfigure(1, weight=1)

        lbl = ctk.CTkLabel(row_frame, text=label_text, width=200, anchor="w")
        lbl.grid(row=0, column=0, padx=(0, 20), sticky="w")
        
        entry = ctk.CTkEntry(row_frame, textvariable=str_var, placeholder_text=placeholder, width=300)
        entry.grid(row=0, column=1, sticky="w")
        
    def _add_dropdown_row(self, label_text, str_var, values, row):
        row_frame = ctk.CTkFrame(self.scroll_frame, fg_color="transparent")
        row_frame.grid(row=row, column=0, columnspan=2, pady=5, sticky="we")
        row_frame.grid_columnconfigure(1, weight=1)

        lbl = ctk.CTkLabel(row_frame, text=label_text, width=200, anchor="w")
        lbl.grid(row=0, column=0, padx=(0, 20), sticky="w")
        
        combo = ctk.CTkOptionMenu(row_frame, variable=str_var, values=values, width=300)
        combo.grid(row=0, column=1, sticky="w")

    def save_settings(self):
        try:
            markup = float(self.markup_var.get() or "0")
            dispatch = int(self.dispatch_time_var.get() or "3")
            
            self.config["listing_defaults"] = {
                "payment_profile": self.payment_var.get().strip(),
                "return_profile": self.return_var.get().strip(),
                "shipping_profile": self.shipping_var.get().strip(),
                "format": self.format_var.get(),
                "duration": self.duration_var.get(),
                "location": self.location_var.get().strip(),
                "dispatch_time_max": dispatch,
                "price_markup_percent": markup
            }
            
            if save_config(self.config):
                self.status_label.configure(text="Settings saved successfully!", text_color="green")
                logger.info("Global settings saved successfully.")
            else:
                self.status_label.configure(text="Failed to save settings to file.", text_color="red")
        except ValueError as e:
            logger.error(f"Validation error during settings save: {e}")
            self.status_label.configure(text="Error: Markup must be a number, Dispatch must be an integer.", text_color="red")
