"""
Current Weather Panel component.
Displays the current weather details: city, temperatures, description, wind, humidity, pressure, sunrise, etc.
"""

import os
import logging
import tkinter as tk
from tkinter import ttk
from typing import Dict, Any, Optional
from PIL import Image, ImageTk

from utils.converter import celsius_to_fahrenheit, bearing_to_compass, mps_to_kmh, mps_to_mph, meters_to_km, meters_to_miles
from utils.formatter import format_date_long, format_unix_time

logger = logging.getLogger(__name__)

class CurrentPanel(ttk.Frame):
    """Widget displaying the current weather conditions."""
    
    def __init__(self, parent: ttk.Widget, **kwargs):
        """Initialize the Current Weather Panel."""
        super().__init__(parent, **kwargs)
        self.weather_data: Optional[Dict[str, Any]] = None
        self.unit: str = "metric"  # 'metric' = °C, 'imperial' = °F
        self.icon_images: Dict[str, ImageTk.PhotoImage] = {}
        
        self._create_widgets()
        
    def _create_widgets(self):
        """Create and lay out child widgets inside this panel."""
        # Main Layout: Two Columns (Left: main temp/city, Right: extra parameters)
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        
        # Left container (City name, temp, icon, weather state description)
        left_frame = ttk.Frame(self, padding=15)
        left_frame.grid(row=0, column=0, sticky="nsew")
        
        self.city_label = ttk.Label(left_frame, text="Search for a city...", font=("Helvetica", 22, "bold"))
        self.city_label.pack(anchor="w", pady=(0, 2))
        
        self.date_label = ttk.Label(left_frame, text="", font=("Helvetica", 11), style="secondary.TLabel")
        self.date_label.pack(anchor="w", pady=(0, 15))
        
        # Temp & Icon Row
        temp_icon_frame = ttk.Frame(left_frame)
        temp_icon_frame.pack(anchor="w", fill="x")
        
        self.icon_label = ttk.Label(temp_icon_frame)
        self.icon_label.pack(side="left", padx=(0, 15))
        
        self.temp_label = ttk.Label(temp_icon_frame, text="", font=("Helvetica", 48, "bold"))
        self.temp_label.pack(side="left")
        
        self.desc_label = ttk.Label(left_frame, text="", font=("Helvetica", 14, "italic"))
        self.desc_label.pack(anchor="w", pady=(5, 0))
        
        # Right container (Extra metrics grid: humidity, wind, pressure, visibility, sunrise/sunset)
        right_frame = ttk.LabelFrame(self, text="Weather Details", padding=15)
        right_frame.grid(row=0, column=1, sticky="nsew", padx=(15, 0), pady=10)
        right_frame.columnconfigure((0, 1), weight=1)
        
        # Helper to create metric rows
        self.detail_labels = {}
        metrics = [
            ("Feels Like", 0, 0),
            ("Wind", 0, 1),
            ("Humidity", 1, 0),
            ("Pressure", 1, 1),
            ("Visibility", 2, 0),
            ("Sunrise/Sunset", 2, 1)
        ]
        
        for name, r, c in metrics:
            container = ttk.Frame(right_frame, padding=5)
            container.grid(row=r, column=c, sticky="nw", padx=10, pady=5)
            
            # Label
            lbl = ttk.Label(container, text=name, font=("Helvetica", 9), style="secondary.TLabel")
            lbl.pack(anchor="w")
            
            # Value
            val = ttk.Label(container, text="--", font=("Helvetica", 11, "bold"))
            val.pack(anchor="w")
            
            self.detail_labels[name] = val

    def update_data(self, data: Dict[str, Any], unit: str, icon_path: Optional[str] = None):
        """
        Update displayed data.
        
        Args:
            data (Dict[str, Any]): One Call or Fallback unified weather payload.
            unit (str): Unit preference ('metric' or 'imperial').
            icon_path (Optional[str]): Path to cached weather icon image.
        """
        self.weather_data = data
        self.unit = unit
        if icon_path:
            self.icon_images["current_icon_path"] = icon_path
        
        current = data.get("current", {})
        timezone_offset = data.get("timezone_offset", 0)
        
        # 1. Update Left Column (City name, date, main temp, description)
        location_name = data.get("location_name", "Unknown Location")
        self.city_label.config(text=location_name)
        
        self.date_label.config(text=format_date_long(current.get("dt", 0), timezone_offset))
        
        # Temperature formatting
        temp_val = current.get("temp", 0)
        if unit == "imperial":
            temp_formatted = f"{round(celsius_to_fahrenheit(temp_val))}°F"
        else:
            temp_formatted = f"{round(temp_val)}°C"
        self.temp_label.config(text=temp_formatted)
        
        # Description
        weather_list = current.get("weather", [])
        description = weather_list[0].get("description", "").title() if weather_list else ""
        self.desc_label.config(text=description)
        
        # 2. Update Weather Icon
        if icon_path and os.path.exists(icon_path):
            try:
                img = Image.open(icon_path)
                img = img.resize((96, 96), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(img)
                self.icon_label.config(image=photo)
                self.icon_label.image = photo  # keep reference
            except Exception as e:
                logger.error(f"Failed to render current weather icon: {e}")
                self.icon_label.config(image="", text="☁️")
        else:
            self.icon_label.config(image="", text="☁️")
            
        # 3. Update Right Column Details
        # Feels Like
        feels_like = current.get("feels_like", 0)
        if unit == "imperial":
            feels_formatted = f"{round(celsius_to_fahrenheit(feels_like))}°F"
        else:
            feels_formatted = f"{round(feels_like)}°C"
        self.detail_labels["Feels Like"].config(text=feels_formatted)
        
        # Wind (Speed & Direction)
        wind_speed = current.get("wind_speed", 0)
        wind_deg = current.get("wind_deg", 0)
        compass_dir = bearing_to_compass(wind_deg)
        if unit == "imperial":
            speed_formatted = f"{round(mps_to_mph(wind_speed))} mph"
        else:
            speed_formatted = f"{round(mps_to_kmh(wind_speed))} km/h"
        self.detail_labels["Wind"].config(text=f"{speed_formatted} {compass_dir}")
        
        # Humidity
        humidity = current.get("humidity", 0)
        self.detail_labels["Humidity"].config(text=f"{humidity}%")
        
        # Pressure
        pressure = current.get("pressure", 0)
        self.detail_labels["Pressure"].config(text=f"{pressure} hPa")
        
        # Visibility
        visibility = current.get("visibility", 0)
        if unit == "imperial":
            vis_formatted = f"{round(meters_to_miles(visibility), 1)} mi"
        else:
            vis_formatted = f"{round(meters_to_km(visibility), 1)} km"
        self.detail_labels["Visibility"].config(text=vis_formatted)
        
        # Sunrise & Sunset
        sunrise = current.get("sunrise", 0)
        sunset = current.get("sunset", 0)
        sunrise_str = format_unix_time(sunrise, timezone_offset, "%I:%M %p")
        sunset_str = format_unix_time(sunset, timezone_offset, "%I:%M %p")
        self.detail_labels["Sunrise/Sunset"].config(text=f"↑ {sunrise_str}\n↓ {sunset_str}")
        
    def re_render_unit(self, unit: str):
        """Switch display unit instantly without re-fetching."""
        if self.weather_data:
            self.update_data(self.weather_data, unit, self.icon_images.get("current_icon_path"))
