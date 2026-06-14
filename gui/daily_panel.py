"""
Daily Forecast Panel component.
Displays the 7-day (or 5-day fallback) weather forecast.
Highlights today's card/row.
"""

import os
import logging
import tkinter as tk
from tkinter import ttk
from typing import Dict, Any, List, Optional
from PIL import Image, ImageTk

from utils.converter import celsius_to_fahrenheit
from utils.formatter import format_to_weekday

logger = logging.getLogger(__name__)

class DailyPanel(ttk.Frame):
    """Widget displaying the multi-day forecast grid/list."""
    
    def __init__(self, parent: ttk.Widget, **kwargs):
        """Initialize the Daily Forecast Panel."""
        super().__init__(parent, **kwargs)
        self.weather_data: Optional[Dict[str, Any]] = None
        self.unit: str = "metric"
        self.icon_cache: Dict[str, ImageTk.PhotoImage] = {}
        self.row_widgets: List[Dict[str, Any]] = []
        
        self._create_widgets()
        
    def _create_widgets(self):
        """Set up the layout container for the daily forecast."""
        header_lbl = ttk.Label(self, text="7-Day Forecast", font=("Helvetica", 14, "bold"))
        header_lbl.pack(anchor="w", pady=(0, 10))
        
        # Grid container for forecast rows
        self.list_container = ttk.Frame(self)
        self.list_container.pack(fill="both", expand=True)
        self.list_container.columnconfigure(0, weight=1)

    def update_data(self, data: Dict[str, Any], unit: str, icon_dir: str):
        """
        Update displayed daily forecast data.
        
        Args:
            data (Dict[str, Any]): Unified weather payload.
            unit (str): Unit preference ('metric' or 'imperial').
            icon_dir (str): Cache directory for weather icons.
        """
        self.weather_data = data
        self.unit = unit
        
        # Clear existing rows
        for widget in self.list_container.winfo_children():
            widget.destroy()
        self.row_widgets.clear()
        
        daily_list = data.get("daily", [])
        timezone_offset = data.get("timezone_offset", 0)
        
        # Dynamic label based on actual number of days returned
        num_days = len(daily_list)
        # Update parent frame label if necessary (optional)
        
        for i, day in enumerate(daily_list):
            weekday = format_to_weekday(day.get("dt", 0), timezone_offset)
            is_today = (weekday == "Today")
            
            # Determine card style (highlight today)
            style_name = "PrimaryCard.TFrame" if is_today else "Card.TFrame"
            relief_type = "solid" if is_today else "flat"
            border_w = 2 if is_today else 0
            
            # Row container
            row_frame = ttk.Frame(self.list_container, padding=12, style=style_name, relief=relief_type, borderwidth=border_w)
            row_frame.grid(row=i, column=0, sticky="ew", pady=4)
            row_frame.columnconfigure(0, weight=3) # Weekday
            row_frame.columnconfigure(1, weight=1) # Icon
            row_frame.columnconfigure(2, weight=4) # Summary/Description
            row_frame.columnconfigure(3, weight=2) # High/Low Temp
            
            # 1. Weekday Name
            lbl_weight = "bold" if is_today else "normal"
            day_lbl = ttk.Label(row_frame, text=weekday, font=("Helvetica", 11, lbl_weight))
            day_lbl.grid(row=0, column=0, sticky="w")
            
            # 2. Weather Icon
            weather_list = day.get("weather", [])
            icon_code = weather_list[0].get("icon", "") if weather_list else ""
            icon_lbl = ttk.Label(row_frame)
            icon_lbl.grid(row=0, column=1, sticky="c")
            
            icon_path = os.path.join(icon_dir, f"{icon_code}.png") if icon_code else ""
            if icon_path and os.path.exists(icon_path):
                try:
                    img = Image.open(icon_path)
                    img = img.resize((36, 36), Image.Resampling.LANCZOS)
                    photo = ImageTk.PhotoImage(img)
                    icon_lbl.config(image=photo)
                    icon_lbl.image = photo  # keep reference
                    self.icon_cache[f"d_{i}"] = photo
                except Exception as e:
                    logger.error(f"Failed to load daily icon: {e}")
                    icon_lbl.config(text="☁️")
            else:
                icon_lbl.config(text="☁️")
                
            # 3. Weather Summary
            summary_desc = day.get("summary", "")
            if not summary_desc and weather_list:
                summary_desc = weather_list[0].get("description", "")
            summary_desc = summary_desc.title()
            
            summary_lbl = ttk.Label(row_frame, text=summary_desc, font=("Helvetica", 10), style="secondary.TLabel")
            summary_lbl.grid(row=0, column=2, sticky="w", padx=10)
            
            # 4. High/Low Temps
            temp_dict = day.get("temp", {})
            min_temp = temp_dict.get("min", 0)
            max_temp = temp_dict.get("max", 0)
            
            temp_lbl = ttk.Label(row_frame, text="", font=("Helvetica", 11, "bold"))
            temp_lbl.grid(row=0, column=3, sticky="e")
            
            # Format text
            self._set_temp_text(temp_lbl, min_temp, max_temp, unit)
            
            # Save references for instant unit toggling
            self.row_widgets.append({
                "label": temp_lbl,
                "raw_min": min_temp,
                "raw_max": max_temp
            })
            
    def _set_temp_text(self, label: ttk.Label, min_t: float, max_t: float, unit: str):
        """Format and set high/low temperature values on the label."""
        if unit == "imperial":
            min_f = round(celsius_to_fahrenheit(min_t))
            max_f = round(celsius_to_fahrenheit(max_t))
            label.config(text=f"{max_f}°  /  {min_f}°")
        else:
            min_c = round(min_t)
            max_c = round(max_t)
            label.config(text=f"{max_c}°  /  {min_c}°")

    def re_render_unit(self, unit: str):
        """Instantly update temperature display unit for all daily rows without calling OWM API."""
        self.unit = unit
        for row in self.row_widgets:
            self._set_temp_text(row["label"], row["raw_min"], row["raw_max"], unit)
