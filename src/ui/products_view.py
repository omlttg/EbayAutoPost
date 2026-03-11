import customtkinter as ctk
import time
import threading
from core.config import load_config, save_config
from core.ebay_api.listing import EbayListingManager, build_inventory_payload, build_offer_payload

class ProductsView(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)

        self.config = load_config()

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
        self._add_mapping_row(4, "price", "Price:", "Select CSV Column for Base Price")
        self._add_mapping_row(5, "condition", "Condition:", "Select CSV Column for Condition (e.g., New, Used)")

        # --- Section: Images ---
        self._add_section_header("2. Image Automation", row=6)
        self._add_mapping_row(7, "pic_url", "Main Picture (PicURL):", "Select CSV Column for Primary Image URL")
        self._add_mapping_row(8, "gallery_urls", "Gallery Pictures:", "Select CSV Column for Additional Images (comma separated)")

        # --- Section: Item Specifics ---
        self._add_section_header("3. Item Specifics (Crucial for SEO)", row=9)
        self._add_mapping_row(10, "brand", "Brand:", "Select CSV Column for Brand Name")
        self._add_mapping_row(11, "mpn", "MPN (Part Number):", "Select CSV Column for MPN")
        self._add_mapping_row(12, "custom_1", "Custom Specific 1:", "Select CSV Column", show_custom_name=True)
        self._add_mapping_row(13, "custom_2", "Custom Specific 2:", "Select CSV Column", show_custom_name=True)

        # Action Buttons
        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.grid(row=3, column=0, columnspan=2, padx=20, pady=20, sticky="ew")
        
        self.status_label = ctk.CTkLabel(self.btn_frame, text="", text_color="green")
        self.status_label.pack(side="left", padx=20, fill="x", expand=True)
        
        self.save_btn = ctk.CTkButton(self.btn_frame, text="Save Mapping", command=self.save_mapping, fg_color="green", hover_color="darkgreen", width=120)
        self.save_btn.pack(side="right", padx=10)

        # --- Bulk Posting Engine ---
        self.engine_frame = ctk.CTkFrame(self)
        self.engine_frame.grid(row=4, column=0, columnspan=2, padx=20, pady=20, sticky="we")
        
        self.progress_label = ctk.CTkLabel(self.engine_frame, text="Ready to upload.", text_color="gray")
        self.progress_label.pack(side="top", pady=(10, 5))
        
        self.progress_bar = ctk.CTkProgressBar(self.engine_frame, width=500)
        self.progress_bar.pack(side="top", pady=5)
        self.progress_bar.set(0)
        
        self.start_btn = ctk.CTkButton(self.engine_frame, text="Start Auto-Posting", command=self.start_upload, font=ctk.CTkFont(weight="bold"), fg_color="#E03131", hover_color="#C92A2A")
        self.start_btn.pack(side="top", pady=10)
        
        self.reload_btn = ctk.CTkButton(self.btn_frame, text="Reload Columns", command=self.refresh_dropdowns, width=130)
        self.reload_btn.pack(side="right", padx=10)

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
                
        self.config["mapping"] = mapping_result
        save_config(self.config)
        
        # To do in later steps: actually save to a config file/db
        import pprint
        print("Saved Mapping config:")
        pprint.pprint(mapping_result)
        
        self.status_label.configure(text="Mapping saved successfully!", text_color="green")

    def start_upload(self):
        """Validates configuration and starts the background upload thread."""
        app = self.master.master
        if not hasattr(app, "shared_data") or app.shared_data.get("df") is None:
            self.status_label.configure(text="Error: No data loaded. Please import CSV.", text_color="red")
            return
            
        mapping = self.config.get("mapping", {})
        if not mapping:
            self.status_label.configure(text="Error: Please map columns and save configuration.", text_color="red")
            return
            
        settings = self.config.get("listing_defaults", {})
        if not settings:
            self.status_label.configure(text="Error: Please configure default settings first.", text_color="red")
            return

        # Disable buttons and reset progress
        self.start_btn.configure(state="disabled")
        self.save_btn.configure(state="disabled")
        self.progress_bar.set(0)
        self.progress_label.configure(text="Initializing upload engine...", text_color="blue")
        
        df = app.shared_data["df"]
        total_rows = len(df)
        
        # Start background thread to prevent UI freezing
        thread = threading.Thread(target=self._upload_thread, args=(df, total_rows, mapping, settings), daemon=True)
        thread.start()

    def _upload_thread(self, df, total_rows, mapping, settings):
        """The actual upload worker thread that posts to eBay."""
        api_manager = EbayListingManager()
        success_count = 0
        error_count = 0
        
        # Re-fetch latest configurations
        self.config = load_config()
        
        for index, row in df.iterrows():
            # Update progress UI safely
            pct = (index + 1) / total_rows
            status_text = f"Processing item {index + 1} of {total_rows}..."
            self.after(0, self.progress_bar.set, pct)
            self.after(0, self.progress_label.configure, {"text": status_text, "text_color": "blue"})
            
            try:
                # Need consistent SKU per product. Fallback to index if MPN isn't mapped
                sku_col = mapping.get("mpn")
                if sku_col and sku_col in row and str(row[sku_col]).strip():
                    sku = str(row[sku_col]).strip().replace(" ", "-")
                else:
                    sku = f"AUTO_SKU_{int(time.time())}_{index}"
                    
                # --- PRE-PROCESSING: LOCAL IMAGE UPLOADS ---
                # Check Main Image
                pic_col = mapping.get("pic_url")
                if pic_col and pic_col in row:
                    img_path = str(row[pic_col]).strip()
                    if img_path and not img_path.startswith("http"):
                        self.after(0, self.progress_label.configure, {"text": f"Uploading local image: {img_path}...", "text_color": "blue"})
                        success, eps_url = api_manager.upload_image_to_eps(img_path)
                        if success:
                            row[pic_col] = eps_url
                        else:
                            print(f"Warning: Failed to upload main image {img_path}: {eps_url}")

                # Check Gallery Images
                gallery_col = mapping.get("gallery_urls")
                if gallery_col and gallery_col in row:
                    gallery_str = str(row[gallery_col]).strip()
                    if gallery_str:
                        new_urls = []
                        for img_path in [u.strip() for u in gallery_str.split(',') if u.strip()]:
                            if not img_path.startswith("http"):
                                self.after(0, self.progress_label.configure, {"text": f"Uploading gallery image: {img_path}...", "text_color": "blue"})
                                success, eps_url = api_manager.upload_image_to_eps(img_path)
                                new_urls.append(eps_url if success else img_path)
                            else:
                                new_urls.append(img_path)
                        row[gallery_col] = ",".join(new_urls)
                        
                self.after(0, self.progress_label.configure, {"text": status_text, "text_color": "blue"})

                # Step 1: Create Inventory Item payload and push
                inv_payload = build_inventory_payload(row, mapping, settings)
                success, msg = api_manager.create_or_replace_inventory_item(sku, inv_payload)
                
                if not success:
                    error_count += 1
                    print(f"Row {index+1} failed at Inventory step: {msg}")
                    continue
                    
                # Step 2: Create Offer Payload and push
                offer_payload = build_offer_payload(sku, row, mapping, settings)
                success, offer_id, msg = api_manager.create_offer(offer_payload)
                
                if not success:
                    error_count += 1
                    print(f"Row {index+1} failed at Offer step: {msg}")
                    continue
                    
                # Step 3: Publish Offer
                success, listing_id, msg = api_manager.publish_offer(offer_id)
                
                if success:
                    success_count += 1
                    print(f"Row {index+1} Successfully Published! Listing ID: {listing_id}")
                else:
                    error_count += 1
                    print(f"Row {index+1} failed at Publish step (Created Offer {offer_id}): {msg}")
                    
            except Exception as e:
                error_count += 1
                import traceback
                print(f"Exception processing row {index+1}: {e}")
                traceback.print_exc()
                
            # Rate limiting safety delay (eBay guidelines recommend delaying bulk calls, e.g. 500ms)
            time.sleep(1.0)
            
        # Complete
        final_text = f"Upload Complete! Success: {success_count}, Errors: {error_count}. Check console for details."
        color = "green" if error_count == 0 else "orange"
        
        self.after(0, self.progress_label.configure, {"text": final_text, "text_color": color})
        self.after(0, self.start_btn.configure, {"state": "normal"})
        self.after(0, self.save_btn.configure, {"state": "normal"})
