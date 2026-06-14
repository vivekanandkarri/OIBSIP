"""
Hourly Forecast Panel component.
Displays a horizontal, scrollable strip of weather cards for the next 24 hours.
"""

import os
import logging
import tkinter as tk
from tkinter import ttk
from typing import Dict, Any, List, Optional
from PIL import Image, ImageTk

from utils.converter import celsius_to_fahrenheit
from utils.formatter import format_to_hour

logger = logging.getLogger(__name__)

class HourlyPanel(ttk.Frame):
    """Widget displaying a horizontal scrollable strip of hourly forecasts."""
    
    def __init__(self, parent: ttk.Widget, **kwargs):
        """Initialize the Hourly Forecast Panel."""
        super().__init__(parent, **kwargs)
        self.weather_data: Optional[Dict[str, Any]] = None
        self.unit: str = "metric"
        self.icon_cache: Dict[str, ImageTk.PhotoImage] = {}
        self.card_widgets: List[Dict[str, ttk.Label]] = []
        
        self._create_widgets()
        
    def _create_widgets(self):
        """Set up the canvas and scrollbar layout for horizontal scrolling."""
        # Create a container frame with a header
        header_lbl = ttk.Label(self, text="24-Hour Forecast", font=("Helvetica", 14, "bold"))
        header_lbl.pack(anchor="w", pady=(0, 10))
        
        # Scrollable Canvas container
        self.scroll_frame = ttk.Frame(self)
        self.scroll_frame.pack(fill="both", expand=True)
        
        style = ttk.Style()
        bg_color = style.lookup("TFrame", "background") or "#1a202c"
        self.canvas = tk.Canvas(self.scroll_frame, height=140, highlightthickness=0, bg=bg_color)
        self.canvas.pack(side="top", fill="x", expand=True)
        
        # Horizontal Scrollbar
        self.scrollbar = ttk.Scrollbar(self.scroll_frame, orient="horizontal", command=self.canvas.xview)
        self.scrollbar.pack(side="bottom", fill="x", pady=(5, 0))
        
        self.canvas.configure(xscrollcommand=self.scrollbar.set)
        
        # Internal Frame that holds all cards
        self.cards_container = ttk.Frame(self.canvas, padding=5)
        # Create window inside canvas
        self.canvas_window = self.canvas.create_window((0, 0), window=self.cards_container, anchor="nw")
        
        # Bind canvas resize and scrolling events
        self.cards_container.bind("<Configure>", self._on_frame_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        
        # Enable mouse wheel scrolling
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        
    def _on_frame_configure(self, event):
        """Reset the scroll region to encompass the inner frame."""
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        
    def _on_canvas_configure(self, event):
        """Adjust canvas width window size if necessary."""
        # Minimum height or width adjustments if needed
        canvas_height = self.cards_container.winfo_reqheight()
        if canvas_height > 140:
            self.canvas.configure(height=canvas_height)

    def _on_mousewheel(self, event):
        """Scroll the canvas horizontally with the mouse wheel."""
        # Only scroll if mouse is over this panel or its children
        x, y = self.winfo_pointerxy()
        widget = self.winfo_containing(x, y)
        if widget and (widget == self.canvas or self.cards_container.winfo_ismapped() and str(widget).startswith(str(self.cards_container))):
            # Windows/macOS mousewheel
            self.canvas.xview_scroll(-1 * int(event.delta / 120), "units")

    def update_data(self, data: Dict[str, Any], unit: str, icon_dir: str):
        """
        Update displayed hourly data.
        
        Args:
            data (Dict[str, Any]): Unified weather payload.
            unit (str): Unit preference ('metric' or 'imperial').
            icon_dir (str): Cache directory for weather icons.
        """
        self.weather_data = data
        self.unit = unit
        
        # Clear existing cards
        for widget in self.cards_container.winfo_children():
            widget.destroy()
        self.card_widgets.clear()
        
        hourly_list = data.get("hourly", [])
        timezone_offset = data.get("timezone_offset", 0)
        
        # Loop through the next 24 hours (8 elements if 3-hour interval fallback, up to 24 elements for 1-hour interval)
        for i, hour in enumerate(hourly_list[:24]):
            card = ttk.Frame(self.cards_container, padding=10, style="Card.TFrame", relief="solid", borderwidth=1)
            card.grid(row=0, column=i, padx=5, pady=5)
            
            # 1. Time Label
            time_str = format_to_hour(hour.get("dt", 0), timezone_offset)
            time_lbl = ttk.Label(card, text=time_str, font=("Helvetica", 9, "bold"))
            time_lbl.pack(pady=(0, 5))
            
            # 2. Icon Label
            weather_list = hour.get("weather", [])
            icon_code = weather_list[0].get("icon", "") if weather_list else ""
            icon_lbl = ttk.Label(card)
            icon_lbl.pack(pady=2)
            
            # Load Icon
            icon_path = os.path.join(icon_dir, f"{icon_code}.png") if icon_code else ""
            if icon_path and os.path.exists(icon_path):
                try:
                    img = Image.open(icon_path)
                    img = img.resize((45, 45), Image.Resampling.LANCZOS)
                    photo = ImageTk.PhotoImage(img)
                    icon_lbl.config(image=photo)
                    icon_lbl.image = photo  # keep reference
                    self.icon_cache[f"h_{i}"] = photo
                except Exception as e:
                    logger.error(f"Failed to load hourly icon: {e}")
                    icon_lbl.config(text="☁️")
            else:
                icon_lbl.config(text="☁️")
                
            # 3. Temp Label
            temp_val = hour.get("temp", 0)
            if unit == "imperial":
                temp_formatted = f"{round(celsius_to_fahrenheit(temp_val))}°"
            else:
                temp_formatted = f"{round(temp_val)}°"
            temp_lbl = ttk.Label(card, text=temp_formatted, font=("Helvetica", 11, "bold"))
            temp_lbl.pack(pady=2)
            
            # 4. Rain/Pop Label (Probability of Precipitation)
            pop_val = hour.get("pop", 0)  # typically 0 to 1
            pop_percent = round(pop_val * 100)
            
            # Show rain label if there is > 0% chance
            pop_lbl = ttk.Label(card, text=f"💧 {pop_percent}%" if pop_percent > 0 else " ", font=("Helvetica", 8), style="secondary.TLabel")
            pop_lbl.pack(pady=(2, 0))
            
            # Store widget references for instant unit toggle
            self.card_widgets.append({
                "temp_label": temp_lbl,
                "raw_temp": temp_val
            })
            
        # Update canvas scroll region
        self.canvas.xview_moveto(0.0)
        style = ttk.Style()
        bg_color = style.lookup("TFrame", "background") or "#1a202c"
        self.canvas.configure(bg=bg_color)
        
    def re_render_unit(self, unit: str):
        """Instantly update temperature display unit for all cards without calling OWM API."""
        self.unit = unit
        for card in self.card_widgets:
            temp_val = card["raw_temp"]
            if unit == "imperial":
                temp_formatted = f"{round(celsius_to_fahrenheit(temp_val))}°"
            else:
                temp_formatted = f"{round(temp_val)}°"
            card["temp_label"].config(text=temp_formatted)
            
    def unbind_events(self):
        """Unbind mousewheel from canvas when app is closed to prevent dangling event handlers."""
        try:
            self.canvas.unbind_all("<MouseWheel>")
        except Exception:
            pass
