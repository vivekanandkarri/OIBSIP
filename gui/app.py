"""
Main Application GUI window for the Weather App.
Integrates current conditions, hourly, and daily panels.
Manages threading, settings, location lookup, OWM api queries, and caching.
"""

import os
import queue
import logging
import threading
from typing import Dict, Any, Optional, List

import tkinter as tk
from tkinter import messagebox
from tkinter import ttk

# Import ttkbootstrap if available, else fallback to standard ttk
try:
    import ttkbootstrap as tb
    from ttkbootstrap.constants import *
    HAS_TTKBOOTSTRAP = True
except ImportError:
    HAS_TTKBOOTSTRAP = False

from gui.current_panel import CurrentPanel
from gui.hourly_panel import HourlyPanel
from gui.daily_panel import DailyPanel

from api.weather_api import WeatherAPI, WeatherAPIError
from api.location import get_auto_location

from utils.cache import load_settings, save_settings, load_weather_cache, save_weather_cache
from utils.formatter import format_unix_time

logger = logging.getLogger(__name__)

class WeatherApp:
    """Main application orchestrator."""
    
    def __init__(self, root: tk.Tk):
        """
        Initialize the Weather Application.
        
        Args:
            root (tk.Tk): The root tkinter/ttkbootstrap window.
        """
        self.root = root
        self.root.title("Antigravity Weather")
        self.root.geometry("1050x750")
        self.root.resizable(True, True)
        
        # Load user configurations
        self.settings = load_settings()
        self.unit = self.settings.get("unit", "metric")
        self.last_location = self.settings.get("last_location", "New York")
        
        # Set up folders
        self.app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.icons_dir = os.path.join(self.app_dir, "assets", "icons")
        os.makedirs(self.icons_dir, exist_ok=True)
        
        # Initialize API key and API client
        from dotenv import load_dotenv
        load_dotenv(os.path.join(self.app_dir, ".env"))
        self.api_key = os.getenv("API_KEY", "")
        
        self.api = WeatherAPI(self.api_key, self.icons_dir)
        
        # UI state variables
        self.is_loading = False
        self.search_queue = queue.Queue()
        
        # Build UI layout
        self._setup_styles()
        self._create_widgets()
        
        # Load Cached Data first for instantaneous render
        self._load_and_render_cache()
        
        # Fetch fresh data in the background
        self.fetch_weather_async(self.last_location, is_initial=True)
        
    def _setup_styles(self):
        """Set up custom frame/button styles for theme integration."""
        style = ttk.Style()
        # Define cards with slightly lighter/different backgrounds for dark theme
        if HAS_TTKBOOTSTRAP:
            # ttkbootstrap themes inherit bootstrap styles automatically
            style.configure("Card.TFrame", background="#2d3748")
            style.configure("PrimaryCard.TFrame", background="#2d3748", bordercolor="#3182ce")
        else:
            style.configure("Card.TFrame", background="#eaeaea", relief="flat")
            style.configure("PrimaryCard.TFrame", background="#d2e4ff", relief="solid")

    def _create_widgets(self):
        """Build and grid all application widgets."""
        # Main Layout: Vertical orientation
        # 1. Search Bar Frame
        # 2. Main Content Frame (Current, Hourly, Daily)
        # 3. Status Bar
        
        main_container = ttk.Frame(self.root, padding=20)
        main_container.pack(fill="both", expand=True)
        
        # Header / Search row
        header_frame = ttk.Frame(main_container)
        header_frame.pack(fill="x", pady=(0, 15))
        
        # Search label
        search_lbl = ttk.Label(header_frame, text="Location:", font=("Helvetica", 10, "bold"))
        search_lbl.pack(side="left", padx=(0, 10))
        
        # Search entry
        self.search_var = tk.StringVar(value=self.last_location)
        self.search_entry = ttk.Entry(header_frame, textvariable=self.search_var, width=30, font=("Helvetica", 10))
        self.search_entry.pack(side="left", padx=(0, 10))
        self.search_entry.bind("<Return>", lambda e: self.on_search())
        
        # Search button
        self.search_btn = ttk.Button(header_frame, text="Search", style="primary.TButton", command=self.on_search)
        self.search_btn.pack(side="left", padx=(0, 10))
        
        # "Use My Location" button
        self.loc_btn = ttk.Button(header_frame, text="📍 Use My Location", style="secondary.TButton", command=self.on_use_location)
        self.loc_btn.pack(side="left", padx=(0, 10))
        
        # Unit Toggle
        self.unit_btn_text = tk.StringVar(value="Switch to °F" if self.unit == "metric" else "Switch to °C")
        self.unit_btn = ttk.Button(header_frame, textvariable=self.unit_btn_text, style="outline.TButton", command=self.toggle_unit)
        self.unit_btn.pack(side="right")
        
        # Loading Indicator (hidden by default)
        self.spinner_lbl = ttk.Label(header_frame, text="⌛ Syncing...", font=("Helvetica", 10, "italic"), style="info.TLabel")
        # will pack/unpack dynamically
        
        # Separator line
        sep = ttk.Separator(main_container, orient="horizontal")
        sep.pack(fill="x", pady=(0, 15))
        
        # Weather Display panels
        # Split into Left pane (Current Conditions) and Right pane (Forecasts)
        panes_frame = ttk.Frame(main_container)
        panes_frame.pack(fill="both", expand=True)
        panes_frame.columnconfigure(0, weight=4) # Left pane
        panes_frame.columnconfigure(1, weight=5) # Right pane
        
        # Left Panel (Current Weather Widget)
        self.current_panel = CurrentPanel(panes_frame, padding=15, relief="solid", borderwidth=1)
        self.current_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        
        # Right Panel Container (Hourly + Daily Widget)
        right_container = ttk.Frame(panes_frame)
        right_container.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        
        # Hourly forecast Widget
        self.hourly_panel = HourlyPanel(right_container, padding=10)
        self.hourly_panel.pack(fill="x", pady=(0, 15))
        
        # Daily forecast Widget
        self.daily_panel = DailyPanel(right_container, padding=10)
        self.daily_panel.pack(fill="both", expand=True)
        
        # Status Bar at bottom
        self.status_var = tk.StringVar(value="Ready")
        self.status_bar = ttk.Label(main_container, textvariable=self.status_var, relief="sunken", anchor="w", font=("Helvetica", 9), style="secondary.TLabel", padding=5)
        self.status_bar.pack(fill="x", side="bottom", pady=(10, 0))

    def toggle_unit(self):
        """Toggle unit configuration between metric and imperial, and refresh UI instantly."""
        if self.unit == "metric":
            self.unit = "imperial"
            self.unit_btn_text.set("Switch to °C")
        else:
            self.unit = "metric"
            self.unit_btn_text.set("Switch to °F")
            
        # Save settings local config
        self.settings["unit"] = self.unit
        save_settings(self.settings)
        
        # Re-render panels with current local dataset
        self.current_panel.re_render_unit(self.unit)
        self.hourly_panel.re_render_unit(self.unit)
        self.daily_panel.re_render_unit(self.unit)
        self.status_var.set(f"Display unit switched to {'Fahrenheit' if self.unit == 'imperial' else 'Celsius'}")

    def on_search(self):
        """Trigger search when Search button is clicked or Enter is pressed."""
        query = self.search_var.get().strip()
        if not query:
            messagebox.showwarning("Input Error", "Please enter a city name, ZIP code, or coordinates.")
            return
        self.fetch_weather_async(query)

    def on_use_location(self):
        """Trigger auto-location detection and weather lookup."""
        self.set_loading(True, "Locating via IP...")
        # Run location detection in a thread
        threading.Thread(target=self._use_location_thread, daemon=True).start()

    def _use_location_thread(self):
        """Background thread logic to query IP location and query weather."""
        try:
            loc_data = get_auto_location()
            lat = loc_data["lat"]
            lon = loc_data["lon"]
            city = loc_data["city"]
            country = loc_data["country"]
            
            location_label = f"{city}, {country}" if country else city
            if loc_data.get("is_fallback"):
                # Location failed, notify and search fallback
                self.root.after(0, lambda: messagebox.showinfo("Location Detection Offline", "Could not detect location. Displaying default location (New York)."))
                
            self._fetch_weather_process(lat, lon, location_label)
        except Exception as e:
            logger.error(f"Error in location thread: {e}")
            self.root.after(0, lambda: self.set_loading(False, f"Location error: {e}"))

    def fetch_weather_async(self, location_query: str, is_initial: bool = False):
        """
        Start asynchronous weather fetch process.
        
        Args:
            location_query (str): City, ZIP, or coordinates search string.
            is_initial (bool): If True, suppresses error popups if offline.
        """
        if self.is_loading:
            return
            
        self.set_loading(True, f"Searching for '{location_query}'...")
        threading.Thread(target=self._fetch_weather_by_query_thread, args=(location_query, is_initial), daemon=True).start()

    def _fetch_weather_by_query_thread(self, query: str, is_initial: bool = False):
        """Background thread mapping location name to coordinates and fetching weather."""
        try:
            # Check if query contains coordinates (e.g., "40.7128, -74.0060" or "40.7128 -74.0060")
            import re
            coords_match = re.match(r"^\s*([+-]?\d+(?:\.\d+)?)\s*[\s,]\s*([+-]?\d+(?:\.\d+)?)\s*$", query)
            if coords_match:
                lat = float(coords_match.group(1))
                lon = float(coords_match.group(2))
                
                # Check range validation
                if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                    raise WeatherAPIError("Coordinates out of range. Latitude must be -90 to 90, Longitude must be -180 to 180.")
                
                # Reverse geocode to get a readable location name
                location_label = self.api.reverse_geocode(lat, lon)
                
                # Fetch weather payload
                self._fetch_weather_process(lat, lon, location_label, is_initial)
                return

            # Otherwise, resolve coordinates via geocoding API
            matches = self.api.resolve_location(query)
            # Pick first match
            match = matches[0]
            lat = match["lat"]
            lon = match["lon"]
            name = match["name"]
            country = match["country"]
            state = match.get("state", "")
            
            # Label
            location_label = f"{name}"
            if state:
                location_label += f", {state}"
            if country:
                location_label += f", {country}"
                
            # 2. Fetch weather payload
            self._fetch_weather_process(lat, lon, location_label, is_initial)
        except WeatherAPIError as api_err:
            logger.error(f"API Error: {api_err}")
            self.root.after(0, self._on_fetch_error, str(api_err), is_initial)
        except Exception as e:
            logger.error(f"Unexpected error in query thread: {e}")
            self.root.after(0, self._on_fetch_error, f"Search failed: {e}", is_initial)

    def _fetch_weather_process(self, lat: float, lon: float, location_label: str, is_initial: bool = False):
        """Fetches the weather data and pre-downloads icons inside a background thread."""
        try:
            # 1. Fetch weather payload
            data = self.api.fetch_weather(lat, lon, location_label)
            
            # 2. Asynchronously download all required weather icons to ensure local presence
            # Current icon
            curr_icon = data.get("current", {}).get("weather", [{}])[0].get("icon", "")
            self.api.download_icon(curr_icon)
            
            # Hourly icons
            for hour in data.get("hourly", [])[:24]:
                h_icon = hour.get("weather", [{}])[0].get("icon", "")
                if h_icon:
                    self.api.download_icon(h_icon)
                    
            # Daily icons
            for day in data.get("daily", []):
                d_icon = day.get("weather", [{}])[0].get("icon", "")
                if d_icon:
                    self.api.download_icon(d_icon)
                    
            # 3. Callback to GUI main thread
            self.root.after(0, self._on_fetch_success, data)
        except WeatherAPIError as api_err:
            self.root.after(0, self._on_fetch_error, str(api_err), is_initial)
        except Exception as e:
            self.root.after(0, self._on_fetch_error, str(e), is_initial)

    def _on_fetch_success(self, data: Dict[str, Any]):
        """Callback executed on Tkinter thread when weather fetch completes successfully."""
        self.set_loading(False, "Weather details synchronized.")
        
        location_name = data.get("location_name", "Unknown Location")
        self.search_var.set(location_name)
        
        # Save successful cache
        save_weather_cache(data, location_name)
        
        # Save last location in settings
        self.settings["last_location"] = location_name
        save_settings(self.settings)
        
        # Render data on panels
        self._render_weather_data(data)

    def _on_fetch_error(self, error_message: str, is_initial: bool = False):
        """Callback executed on Tkinter thread if search or network fails."""
        self.set_loading(False, f"Error: {error_message}")
        
        # Handle initial silent background failure (when cache is available)
        if is_initial:
            cache_payload = load_weather_cache()
            if cache_payload:
                timestamp = cache_payload.get("timestamp", 0)
                from datetime import datetime
                time_str = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")
                self.status_var.set(f"Offline mode. Displaying cached data from {time_str} (Sync failed).")
                return
        
        # Handle API rate limit error explicitly
        if "rate limit" in error_message.lower():
            cache_payload = load_weather_cache()
            if cache_payload:
                cached_data = cache_payload.get("weather_data", {})
                location_name = cache_payload.get("location_name", "")
                timestamp = cache_payload.get("timestamp", 0)
                
                self.search_var.set(location_name)
                self._render_weather_data(cached_data)
                
                from datetime import datetime
                time_str = datetime.fromtimestamp(timestamp).strftime("%b %d, %I:%M %p")
                warning_msg = f"API rate limit reached. Showing cached data from {time_str}."
                self.status_var.set(warning_msg)
                messagebox.showwarning("API Rate Limit Reached", f"{warning_msg}\nPlease try again later.")
            else:
                messagebox.showerror("Weather Synchronization Failed", "API rate limit reached, and no cached data is available.")
            return

        # Show friendly popups depending on error
        if "timeout" in error_message.lower():
            retry = messagebox.askretrycancel("Connection Timeout", f"{error_message}\nWould you like to try again?")
            if retry:
                self.fetch_weather_async(self.search_var.get())
        elif "not found" in error_message.lower():
            # Suggestion alert
            messagebox.showerror("Location Not Found", f"{error_message}\n\nSearch Tips:\n- Use 'City, Country' format (e.g. 'Paris, FR')\n- Check spelling\n- Enter coordinates directly ('40.7128, -74.0060')")
        else:
            messagebox.showerror("Weather Synchronization Failed", error_message)

    def _render_weather_data(self, data: Dict[str, Any]):
        """Render parsed weather dictionary into respective panels."""
        current = data.get("current", {})
        curr_icon = current.get("weather", [{}])[0].get("icon", "")
        current_icon_path = os.path.join(self.icons_dir, f"{curr_icon}.png") if curr_icon else None
        
        # Update current conditions panel
        self.current_panel.update_data(data, self.unit, current_icon_path)
        
        # Update hourly forecast panel
        self.hourly_panel.update_data(data, self.unit, self.icons_dir)
        
        # Update daily forecast panel
        self.daily_panel.update_data(data, self.unit, self.icons_dir)
        
        # Update status bar timestamp
        api_mode = data.get("api_mode", "onecall")
        mode_label = "One Call API 3.0" if api_mode == "onecall" else "Standard Fallback API"
        self.status_var.set(f"Data sync: {format_unix_time(current.get('dt', 0), data.get('timezone_offset', 0), '%b %d, %I:%M %p')} via {mode_label}")

    def _load_and_render_cache(self):
        """Read and render weather cache if it exists for instant display on launch."""
        cache_payload = load_weather_cache()
        if cache_payload:
            cached_data = cache_payload.get("weather_data", {})
            location_name = cache_payload.get("location_name", "")
            timestamp = cache_payload.get("timestamp", 0)
            
            logger.info(f"Rendering cached weather data for '{location_name}'...")
            self.search_var.set(location_name)
            self._render_weather_data(cached_data)
            
            # Print timestamp warning in status bar
            from datetime import datetime
            time_str = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")
            self.status_var.set(f"Displaying offline cached data from {time_str}. Syncing fresh data...")

    def set_loading(self, loading: bool, message: str = ""):
        """Toggle spinner visibility and widget interactivity states during network calls."""
        self.is_loading = loading
        if loading:
            self.status_var.set(message)
            self.spinner_lbl.pack(side="left", padx=10)
            self.search_btn.config(state="disabled")
            self.loc_btn.config(state="disabled")
            self.search_entry.config(state="disabled")
        else:
            self.status_var.set(message)
            self.spinner_lbl.pack_forget()
            self.search_btn.config(state="normal")
            self.loc_btn.config(state="normal")
            self.search_entry.config(state="normal")
            
    def on_close(self):
        """Cleanup bindings and release widgets on window close."""
        self.hourly_panel.unbind_events()
        self.root.destroy()
