import customtkinter as ctk
import os
import sys

# Set default theme
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("eBay Auto-Posting System")
        self.geometry("900x600")

        # Configure grid layout
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # Create sidebar frame with widgets
        self.sidebar_frame = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(5, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="eBay Auto-Post", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        self.nav_auth_btn = ctk.CTkButton(self.sidebar_frame, text="Accounts & API", command=self.show_auth_frame)
        self.nav_auth_btn.grid(row=1, column=0, padx=20, pady=10)

        self.nav_import_btn = ctk.CTkButton(self.sidebar_frame, text="CSV Import", command=self.show_import_frame)
        self.nav_import_btn.grid(row=2, column=0, padx=20, pady=10)

        self.nav_products_btn = ctk.CTkButton(self.sidebar_frame, text="Products", command=self.show_products_frame)
        self.nav_products_btn.grid(row=3, column=0, padx=20, pady=10)

        self.nav_settings_btn = ctk.CTkButton(self.sidebar_frame, text="Settings", command=self.show_settings_frame)
        self.nav_settings_btn.grid(row=4, column=0, padx=20, pady=10)

        self.appearance_mode_label = ctk.CTkLabel(self.sidebar_frame, text="Appearance Mode:", anchor="w")
        self.appearance_mode_label.grid(row=6, column=0, padx=20, pady=(10, 0))
        self.appearance_mode_optionemenu = ctk.CTkOptionMenu(self.sidebar_frame, values=["Light", "Dark", "System"],
                                                                       command=self.change_appearance_mode_event)
        self.appearance_mode_optionemenu.grid(row=7, column=0, padx=20, pady=(10, 20))
        self.appearance_mode_optionemenu.set("System")

        # Main content area
        self.main_content_frame = ctk.CTkFrame(self)
        self.main_content_frame.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")
        
        # Application State for sharing data between views
        self.shared_data = {
            "df": None,        # The imported pandas DataFrame
            "columns": []      # List of column headers from the DataFrame
        }

        # Initialize views mapping
        self.frames = {}

        # Import views here to avoid circular imports later, or define them in separate files
        from ui.auth_view import AuthView
        from ui.import_view import ImportView
        from ui.products_view import ProductsView
        from ui.settings_view import SettingsView
        
        # Setup views
        self.frames["auth"] = AuthView(self.main_content_frame)
        self.frames["import"] = ImportView(self.main_content_frame)
        self.frames["products"] = ProductsView(self.main_content_frame)
        self.frames["settings"] = SettingsView(self.main_content_frame)

        # Show initial frame
        self.show_auth_frame()

    def change_appearance_mode_event(self, new_appearance_mode: str):
        ctk.set_appearance_mode(new_appearance_mode)

    def create_placeholder_frame(self):
        frame = ctk.CTkFrame(self.main_content_frame, fg_color="transparent")
        label = ctk.CTkLabel(frame, text="Content Area (Work In Progress)", font=ctk.CTkFont(size=24))
        label.pack(expand=True)
        return frame

    def hide_all_frames(self):
        for frame in self.frames.values():
            frame.grid_forget()

    def _show_frame(self, frame_name):
        self.hide_all_frames()
        self.frames[frame_name].grid(row=0, column=0, sticky="nsew")
        self.main_content_frame.grid_rowconfigure(0, weight=1)
        self.main_content_frame.grid_columnconfigure(0, weight=1)
        
        # If showing the products frame, tell it to update its dropdowns
        if frame_name == "products" and hasattr(self.frames["products"], "refresh_dropdowns"):
            self.frames["products"].refresh_dropdowns()

    def show_auth_frame(self):
        self._show_frame("auth")
        
    def show_import_frame(self):
        self._show_frame("import")
        
    def show_products_frame(self):
        self._show_frame("products")
        
    def show_settings_frame(self):
        self._show_frame("settings")

if __name__ == "__main__":
    # Add src to the path so we can resolve local imports properly
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    app = App()
    app.mainloop()
