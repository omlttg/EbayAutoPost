import customtkinter as ctk

class ProductsView(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)

        # Title
        self.title_label = ctk.CTkLabel(self, text="Category & Item Specifics Mapping", font=ctk.CTkFont(size=24, weight="bold"))
        self.title_label.grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 10), sticky="w")

        # Instruction
        self.instr_label = ctk.CTkLabel(self, text="Map your CSV columns to eBay's corresponding fields. This automation ensures all products are categorized correctly with proper item specifics and image galleries.", wraplength=600, justify="left")
        self.instr_label.grid(row=1, column=0, columnspan=2, padx=20, pady=(0, 20), sticky="w")
        
        # Store references to option menus to update them dynamically
        self.mapping_dropdowns = {}
        self.custom_specific_entries = []

        # Configure layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Mapping Container
        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.grid(row=2, column=0, columnspan=2, padx=20, pady=10, sticky="nsew")
        self.scroll_frame.grid_columnconfigure(1, weight=1)

        # --- Section: Standard eBay Fields ---
        self._add_section_header("1. Core Product Fields")
        self._add_mapping_row(1, "title", "eBay Title:", "Select CSV Column for Title")
        self._add_mapping_row(2, "description", "eBay Description:", "Select CSV Column for HTML Description")
        self._add_mapping_row(3, "category_id", "eBay Category ID:", "Select CSV Column for Category ID")
        self._add_mapping_row(4, "condition", "Condition:", "Select CSV Column for Condition (e.g., New, Used)")

        # --- Section: Images ---
        self._add_section_header("2. Image Automation", row=5)
        self._add_mapping_row(6, "pic_url", "Main Picture (PicURL):", "Select CSV Column for Primary Image URL")
        self._add_mapping_row(7, "gallery_urls", "Gallery Pictures:", "Select CSV Column for Additional Images (comma separated)")

        # --- Section: Item Specifics ---
        self._add_section_header("3. Item Specifics (Crucial for SEO)", row=8)
        self._add_mapping_row(9, "brand", "Brand:", "Select CSV Column for Brand Name")
        self._add_mapping_row(10, "mpn", "MPN (Part Number):", "Select CSV Column for MPN")
        self._add_mapping_row(11, "custom_1", "Custom Specific 1:", "Select CSV Column", show_custom_name=True)
        self._add_mapping_row(12, "custom_2", "Custom Specific 2:", "Select CSV Column", show_custom_name=True)

        # Action Buttons
        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.grid(row=3, column=0, columnspan=2, padx=20, pady=20, sticky="e")
        
        self.status_label = ctk.CTkLabel(self.btn_frame, text="", text_color="green")
        self.status_label.pack(side="left", padx=20)
        
        self.save_btn = ctk.CTkButton(self.btn_frame, text="Save Mapping Configuration", command=self.save_mapping, fg_color="green", hover_color="darkgreen")
        self.save_btn.pack(side="right", padx=10)
        
        self.reload_btn = ctk.CTkButton(self.btn_frame, text="Reload Columns from CSV", command=self.refresh_dropdowns)
        self.reload_btn.pack(side="right", padx=10)

    def _add_section_header(self, text, row=0):
        header = ctk.CTkLabel(self.scroll_frame, text=text, font=ctk.CTkFont(size=16, weight="bold"), text_color="#3484F0")
        header.grid(row=row, column=0, columnspan=2, pady=(20, 10), sticky="w")

    def _add_mapping_row(self, row, key, label_text, default_dropdown_text, show_custom_name=False):
        row_frame = ctk.CTkFrame(self.scroll_frame, fg_color="transparent")
        row_frame.grid(row=row, column=0, columnspan=2, pady=5, sticky="we")
        row_frame.grid_columnconfigure(1, weight=1)

        if show_custom_name:
            # Editable Label
            entry = ctk.CTkEntry(row_frame, width=150, placeholder_text="e.g. Color, Size")
            entry.grid(row=0, column=0, padx=(0, 20), sticky="w")
            self.custom_specific_entries.append((key, entry))
        else:
            # Fixed Label
            lbl = ctk.CTkLabel(row_frame, text=label_text, width=150, anchor="w")
            lbl.grid(row=0, column=0, padx=(0, 20), sticky="w")

        # Dropdown for CSV Columns
        combo = ctk.CTkOptionMenu(row_frame, values=["-- Not Mapped --"], width=300)
        combo.set("-- Not Mapped --" if show_custom_name else default_dropdown_text)
        combo.grid(row=0, column=1, sticky="w")
        
        self.mapping_dropdowns[key] = combo

    def refresh_dropdowns(self):
        """Update all option menus with columns from the loaded DataFrame"""
        columns = ["-- Not Mapped --"]
        
        # safely access shared data on the main App instance (self.master = main_content_frame, self.master.master = App)
        if hasattr(self.master.master, "shared_data") and self.master.master.shared_data.get("columns"):
            columns.extend(self.master.master.shared_data["columns"])
            
            # Automatically try to pre-select based on common column names
            for key, combo in self.mapping_dropdowns.items():
                combo.configure(values=columns)
                current_val = combo.get()
                
                # If it's already a valid column, keep it
                if current_val in columns:
                    continue
                    
                # Intelligent Auto-mapping heuristics
                key_lower = key.lower()
                for col in columns:
                    col_lower = col.lower()
                    if col_lower == key_lower:
                        combo.set(col)
                        break
                    elif key_lower == "pic_url" and ("image" in col_lower or "pic" in col_lower):
                        combo.set(col)
                        break
                    elif key_lower == "category_id" and "category" in col_lower:
                        combo.set(col)
                        break
        else:
            self.status_label.configure(text="No CSV loaded. Please go to Import Data first.", text_color="orange")
            for combo in self.mapping_dropdowns.values():
                combo.configure(values=["-- Not Mapped --"])

    def save_mapping(self):
        mapping_result = {}
        for key, combo in self.mapping_dropdowns.items():
            val = combo.get()
            if val != "-- Not Mapped --" and not val.startswith("Select CSV"):
                
                # Handling custom specifics
                if key.startswith("custom_"):
                    # Find the corresponding entry widget
                    custom_name = ""
                    for c_key, entry in self.custom_specific_entries:
                        if c_key == key:
                            custom_name = entry.get().strip()
                            break
                    
                    if custom_name:
                        mapping_result[key] = {"csv_column": val, "ebay_name": custom_name}
                else:
                    mapping_result[key] = val
                
        # To do in later steps: actually save to a config file/db
        import pprint
        print("Saved Mapping config:")
        pprint.pprint(mapping_result)
        
        self.status_label.configure(text="Mapping saved successfully!", text_color="green")
