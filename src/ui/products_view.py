import customtkinter as ctk
import time
import threading
from core.config import load_config, save_config, get_logger
from core.ebay_api.listing import EbayListingManager, validate_listings
from tkinter import messagebox

logger = get_logger(__name__)

class ProductsView(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)

        self.config = load_config()
        self.mapping_dropdowns = {}
        self.custom_specific_entries = []

        self._build_header()
        self._init_scroll_frame()
        self._build_core_product_mapping()
        self._build_image_mapping()
        self._build_item_specifics_mapping()
        self._build_action_buttons()
        self._build_posting_engine()

        self.after(200, self._apply_linux_scroll_fix)

    def _build_header(self):
        self.title_label = ctk.CTkLabel(self, text="Category & Item Specifics Mapping", font=ctk.CTkFont(size=24, weight="bold"))
        self.title_label.grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 10), sticky="w")

        self.instr_label = ctk.CTkLabel(self, text="Map your CSV columns to eBay's corresponding fields. This automation ensures all products are categorized correctly with proper item specifics and image galleries.", wraplength=600, justify="left")
        self.instr_label.grid(row=1, column=0, columnspan=2, padx=20, pady=(0, 20), sticky="w")
        
    def _init_scroll_frame(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.grid(row=2, column=0, columnspan=2, padx=20, pady=10, sticky="nsew")
        self.scroll_frame.grid_columnconfigure(1, weight=1)

    def _build_core_product_mapping(self):
        self._add_section_header("1. Core Product Fields")
        self._add_mapping_row(1, "title", "eBay Title:", "Select CSV Column for Title")
        self._add_mapping_row(2, "description", "eBay Description:", "Select CSV Column for HTML Description")
        self._add_mapping_row(3, "category_id", "eBay Category ID:", "Select CSV Column for Category ID")
        self._add_mapping_row(4, "price", "Price:", "Select CSV Column for Base Price")
        self._add_mapping_row(5, "condition", "Condition:", "Select CSV Column for Condition (e.g., New, Used)")

    def _build_image_mapping(self):
        self._add_section_header("2. Image Automation", row=6)
        self._add_mapping_row(7, "pic_url", "Main Picture (PicURL):", "Select CSV Column for Primary Image URL")
        self._add_mapping_row(8, "gallery_urls", "Gallery Pictures:", "Select CSV Column for Additional Images (comma separated)")

    def _build_item_specifics_mapping(self):
        self._add_section_header("3. Item Specifics (Crucial for SEO)", row=9)
        self._add_mapping_row(10, "brand", "Brand:", "Select CSV Column for Brand Name")
        self._add_mapping_row(11, "mpn", "MPN (Part Number):", "Select CSV Column for MPN")
        self._add_mapping_row(12, "custom_1", "Custom Specific 1:", "Select CSV Column", show_custom_name=True)
        self._add_mapping_row(13, "custom_2", "Custom Specific 2:", "Select CSV Column", show_custom_name=True)

    def _build_action_buttons(self):
        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.grid(row=3, column=0, columnspan=2, padx=20, pady=20, sticky="ew")
        
        self.status_label = ctk.CTkLabel(self.btn_frame, text="", text_color="green")
        self.status_label.pack(side="left", padx=20, fill="x", expand=True)
        
        self.save_btn = ctk.CTkButton(self.btn_frame, text="Save Mapping", command=self.save_mapping, fg_color="green", hover_color="darkgreen", width=120)
        self.save_btn.pack(side="right", padx=10)
        
        self.validate_btn = ctk.CTkButton(self.btn_frame, text="Validate Data", command=self.run_validation, fg_color="#F08C00", hover_color="#E67700", width=120)
        self.validate_btn.pack(side="right", padx=10)
        
        self.reload_btn = ctk.CTkButton(self.btn_frame, text="Reload Columns", command=self.refresh_dropdowns, width=130)
        self.reload_btn.pack(side="right", padx=10)

    def _build_posting_engine(self):
        self.engine_frame = ctk.CTkFrame(self)
        self.engine_frame.grid(row=4, column=0, columnspan=2, padx=20, pady=20, sticky="we")
        
        self.progress_label = ctk.CTkLabel(self.engine_frame, text="Ready to upload.", text_color="gray")
        self.progress_label.pack(side="top", pady=(10, 5))
        
        self.progress_bar = ctk.CTkProgressBar(self.engine_frame, width=500)
        self.progress_bar.pack(side="top", pady=5)
        self.progress_bar.set(0)
        
        self.start_btn = ctk.CTkButton(self.engine_frame, text="Start Auto-Posting", command=self.start_upload, font=ctk.CTkFont(weight="bold"), fg_color="#E03131", hover_color="#C92A2A")
        self.start_btn.pack(side="top", pady=10)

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

    def run_validation(self, silent_success=False):
        """Checks for common data errors before posting."""
        app = self.master.master
        if not hasattr(app, "shared_data") or app.shared_data.get("df") is None:
            messagebox.showerror("Error", "No data loaded. Please import CSV first.")
            return False
            
        mapping = self.config.get("mapping", {})
        if not mapping:
            messagebox.showerror("Error", "Please map columns and save configuration first.")
            return False
            
        settings = self.config.get("listing_defaults", {})
        
        df = app.shared_data["df"]
        errors = validate_listings(df, mapping, settings)
        
        if errors:
            error_msg = "Found the following issues in your data:\n\n"
            # Show first 10 errors to avoid huge dialog
            for err in errors[:10]:
                error_msg += f"- Row {err['row']} ({err['field']}): {err['message']}\n"
            
            if len(errors) > 10:
                error_msg += f"\n...and {len(errors) - 10} more errors."
            
            error_msg += "\n\nDo you want to proceed with uploading anyway?"
            return messagebox.askyesno("Data Validation Issues", error_msg)
        
        if not silent_success:
            messagebox.showinfo("Success", "Validation Passed! Your data looks ready for eBay.")
        return True

    def start_upload(self):
        """Validates configuration and starts the background upload thread."""
        # Pre-flight check
        if not self.run_validation(silent_success=True):
            return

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
        """Delegates upload processing to the API Manager."""
        api_manager = EbayListingManager()
        
        def update_ui(current_index, total, status_text):
            pct = (current_index + 1) / total
            self.after(0, self.progress_bar.set, pct)
            self.after(0, self.progress_label.configure, {"text": status_text, "text_color": "blue"})
            
        success_count, error_count = api_manager.process_bulk_upload(df, mapping, settings, update_ui)
            
        final_text = f"Upload Complete! Success: {success_count}, Errors: {error_count}. Check console for details."
        color = "green" if error_count == 0 else "orange"
        
        self.after(0, self.progress_label.configure, {"text": final_text, "text_color": color})
        self.after(0, self.start_btn.configure, {"state": "normal"})
        self.after(0, self.save_btn.configure, {"state": "normal"})
