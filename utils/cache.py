"""
Cache manager for the Weather Application.
Saves and loads weather payloads and user configurations (units, theme, last location).
"""

import os
import json
import logging
from typing import Any, Dict, Optional

# Setup basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Determine cache paths
APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_FILE = os.path.join(APP_DIR, "weather_cache.json")
SETTINGS_FILE = os.path.join(APP_DIR, "settings_config.json")

# Default settings
DEFAULT_SETTINGS = {
    "unit": "metric",            # 'metric' (Celsius) or 'imperial' (Fahrenheit)
    "last_location": "New York", # Default location
    "theme": "superhero"         # ttkbootstrap theme
}

def load_settings() -> Dict[str, Any]:
    """Load settings from settings_config.json, or create default settings if not exists."""
    if not os.path.exists(SETTINGS_FILE):
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS.copy()
    
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Ensure all default keys exist
            settings = DEFAULT_SETTINGS.copy()
            settings.update(data)
            return settings
    except Exception as e:
        logger.error(f"Failed to load settings: {e}")
        return DEFAULT_SETTINGS.copy()

def save_settings(settings: Dict[str, Any]) -> None:
    """Save settings to settings_config.json."""
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=4, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Failed to save settings: {e}")

def load_weather_cache() -> Optional[Dict[str, Any]]:
    """
    Load the cached weather data if it exists.
    
    Returns:
        Optional[Dict[str, Any]]: The cached weather payload or None.
    """
    if not os.path.exists(CACHE_FILE):
        return None
        
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load weather cache: {e}")
        return None

def save_weather_cache(data: Dict[str, Any], location_name: str) -> None:
    """
    Cache the successful weather API payload with timestamp.
    
    Args:
        data (Dict[str, Any]): The API response payload.
        location_name (str): The search query or coordinates string.
    """
    import time
    cache_payload = {
        "timestamp": int(time.time()),
        "location_name": location_name,
        "weather_data": data
    }
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache_payload, f, indent=4, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Failed to save weather cache: {e}")
