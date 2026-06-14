"""
Weather API client for OpenWeatherMap.
Supports One Call 3.0 API with automatic fallback to standard Current and 5-Day Forecast APIs.
Includes location resolving and asynchronous icon downloading with caching.
"""

import os
import logging
import requests
from typing import Dict, Any, List, Tuple, Optional
from collections import defaultdict

# Configure logging
logger = logging.getLogger(__name__)

# Base URLs
GEO_API_URL = "http://api.openweathermap.org/geo/1.0/direct"
ONECALL_API_URL = "https://api.openweathermap.org/data/3.0/onecall"
CURRENT_WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
FORECAST_WEATHER_URL = "https://api.openweathermap.org/data/2.5/forecast"
ICON_URL_TEMPLATE = "https://openweathermap.org/img/wn/{}@2x.png"

class WeatherAPIError(Exception):
    """Custom exception for Weather API issues."""
    pass

class WeatherAPI:
    """OpenWeatherMap API interaction class."""
    
    def __init__(self, api_key: str, cache_dir: str):
        """
        Initialize the Weather API client.
        
        Args:
            api_key (str): OpenWeatherMap API Key.
            cache_dir (str): Directory where icon assets are cached.
        """
        self.api_key = api_key
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)
        
    def resolve_location(self, query: str) -> List[Dict[str, Any]]:
        """
        Resolve a city name, ZIP code, or state into latitude, longitude, and country details.
        
        Args:
            query (str): The location string searched by the user.
            
        Returns:
            List[Dict[str, Any]]: List of resolved location matches.
        """
        if not self.api_key or "api_key_here" in self.api_key or self.api_key.strip() == "":
            raise WeatherAPIError("API Key is missing. Please configure your actual OpenWeatherMap API Key in the .env file.")
            
        params = {
            "q": query,
            "limit": 5,
            "appid": self.api_key
        }
        
        try:
            response = requests.get(GEO_API_URL, params=params, timeout=10)
            
            if response.status_code == 429:
                raise WeatherAPIError("API rate limit reached.")
                
            if response.status_code == 401:
                raise WeatherAPIError("Invalid API Key. Please verify your OpenWeatherMap credentials.")
                
            response.raise_for_status()
            results = response.json()
            
            if not results:
                raise WeatherAPIError(f"Location '{query}' not found. Try spelling it differently or add a country code.")
                
            return [
                {
                    "name": item.get("name"),
                    "lat": item.get("lat"),
                    "lon": item.get("lon"),
                    "country": item.get("country"),
                    "state": item.get("state", "")
                }
                for item in results
            ]
        except requests.Timeout:
            raise WeatherAPIError("Network timeout while searching location. Please check your connection.")
        except requests.RequestException as e:
            raise WeatherAPIError(f"Network error: {e}")

    def fetch_weather(self, lat: float, lon: float, location_name: str = "") -> Dict[str, Any]:
        """
        Fetch weather data for the coordinates.
        Attempts One Call 3.0 first, falls back to Current + 5-day/3-hour Forecast if unauthorized/forbidden.
        
        Args:
            lat (float): Latitude.
            lon (float): Longitude.
            location_name (str): The name of the location for labels.
            
        Returns:
            Dict[str, Any]: Standardized weather data dict compatible with the GUI panels.
        """
        if not self.api_key or "api_key_here" in self.api_key or self.api_key.strip() == "":
            raise WeatherAPIError("API Key is missing. Please configure your actual OpenWeatherMap API Key in the .env file.")
            
        # Try One Call 3.0 API
        onecall_params = {
            "lat": lat,
            "lon": lon,
            "exclude": "minutely",
            "units": "metric",  # Fetch metric by default; GUI handles Celsius/Fahrenheit conversion
            "appid": self.api_key
        }
        
        try:
            logger.info("Attempting to fetch One Call 3.0 API weather data...")
            response = requests.get(ONECALL_API_URL, params=onecall_params, timeout=10)
            
            if response.status_code == 429:
                raise WeatherAPIError("API rate limit reached.")
                
            if response.status_code in (401, 403, 404):
                # 401: Unauthorized (bad key), 403: Forbidden (One Call 3.0 subscription not active)
                logger.warning(f"One Call 3.0 API returned status {response.status_code}. Falling back to standard APIs...")
                return self._fetch_weather_fallback(lat, lon, location_name)
                
            response.raise_for_status()
            data = response.json()
            data["api_mode"] = "onecall"
            data["location_name"] = location_name
            return data
            
        except requests.Timeout:
            raise WeatherAPIError("Network timeout fetching weather data. Please check your connection.")
        except requests.RequestException as e:
            logger.warning(f"One Call 3.0 API request failed: {e}. Attempting fallback...")
            try:
                return self._fetch_weather_fallback(lat, lon, location_name)
            except Exception as fallback_err:
                if isinstance(fallback_err, WeatherAPIError):
                    raise fallback_err
                raise WeatherAPIError(f"Failed to fetch weather: {fallback_err}")

    def _fetch_weather_fallback(self, lat: float, lon: float, location_name: str) -> Dict[str, Any]:
        """
        Fallback weather retrieval using Current Weather API + 5-Day/3-Hour Forecast API.
        Transforms the response into a unified format matching One Call 3.0 structure.
        """
        params = {
            "lat": lat,
            "lon": lon,
            "units": "metric",
            "appid": self.api_key
        }
        
        try:
            # 1. Fetch Current Weather
            curr_res = requests.get(CURRENT_WEATHER_URL, params=params, timeout=10)
            if curr_res.status_code == 429:
                raise WeatherAPIError("API rate limit reached.")
            if curr_res.status_code == 401:
                raise WeatherAPIError("Invalid API Key. Please verify your OpenWeatherMap credentials.")
            curr_res.raise_for_status()
            curr_data = curr_res.json()
            
            # 2. Fetch 5-Day / 3-Hour Forecast
            fore_res = requests.get(FORECAST_WEATHER_URL, params=params, timeout=10)
            if fore_res.status_code == 429:
                raise WeatherAPIError("API rate limit reached.")
            fore_res.raise_for_status()
            fore_data = fore_res.json()
            
            # 3. Transform data to mimic One Call 3.0 format
            timezone_offset = curr_data.get("timezone", 0)
            
            # Setup current panel data
            current_transformed = {
                "dt": curr_data.get("dt"),
                "sunrise": curr_data.get("sys", {}).get("sunrise"),
                "sunset": curr_data.get("sys", {}).get("sunset"),
                "temp": curr_data.get("main", {}).get("temp"),
                "feels_like": curr_data.get("main", {}).get("feels_like"),
                "pressure": curr_data.get("main", {}).get("pressure"),
                "humidity": curr_data.get("main", {}).get("humidity"),
                "visibility": curr_data.get("visibility"),
                "wind_speed": curr_data.get("wind", {}).get("speed"),
                "wind_deg": curr_data.get("wind", {}).get("deg"),
                "weather": curr_data.get("weather", [])
            }
            
            # Setup hourly forecast (OpenWeatherMap provides 3-hour steps. We extract first 8 = 24 hours)
            hourly_list = []
            for item in fore_data.get("list", [])[:8]:
                hourly_list.append({
                    "dt": item.get("dt"),
                    "temp": item.get("main", {}).get("temp"),
                    "pop": item.get("pop", 0),  # Probability of precipitation
                    "weather": item.get("weather", [])
                })
                
            # Setup daily forecast (aggregate 3-hour segments into daily bins)
            daily_bins = defaultdict(list)
            for item in fore_data.get("list", []):
                # Calculate the local date string for grouping
                dt_val = item.get("dt")
                # Group by date based on the timezone offset
                from datetime import datetime, timezone, timedelta
                local_dt = datetime.fromtimestamp(dt_val, tz=timezone(timedelta(seconds=timezone_offset)))
                date_str = local_dt.strftime("%Y-%m-%d")
                daily_bins[date_str].append(item)
            
            daily_list = []
            # Sort days chronologically
            for date_str, items in sorted(daily_bins.items())[:6]:  # typically 5-6 days available
                temps = [x.get("main", {}).get("temp") for x in items]
                min_temp = min(temps) if temps else 0
                max_temp = max(temps) if temps else 0
                
                # Pick weather condition representing mid-day if possible, else the first one
                mid_index = len(items) // 2
                rep_item = items[mid_index] if items else {}
                
                # Retrieve sunset/sunrise from current if it matches today, else estimate/leave out
                dt_day = items[0].get("dt")
                
                daily_list.append({
                    "dt": dt_day,
                    "sunrise": curr_data.get("sys", {}).get("sunrise") if date_str == datetime.fromtimestamp(curr_data.get("dt"), tz=timezone(timedelta(seconds=timezone_offset))).strftime("%Y-%m-%d") else None,
                    "sunset": curr_data.get("sys", {}).get("sunset") if date_str == datetime.fromtimestamp(curr_data.get("dt"), tz=timezone(timedelta(seconds=timezone_offset))).strftime("%Y-%m-%d") else None,
                    "temp": {
                        "min": min_temp,
                        "max": max_temp
                    },
                    "weather": rep_item.get("weather", []),
                    "summary": rep_item.get("weather", [{}])[0].get("description", "variable conditions")
                })
                
            unified_payload = {
                "lat": lat,
                "lon": lon,
                "timezone": location_name or curr_data.get("name", "Unknown"),
                "timezone_offset": timezone_offset,
                "current": current_transformed,
                "hourly": hourly_list,
                "daily": daily_list,
                "api_mode": "fallback",
                "location_name": location_name or f"{curr_data.get('name')}, {curr_data.get('sys', {}).get('country')}"
            }
            
            logger.info("Successfully fetched and structured weather data in fallback mode.")
            return unified_payload
            
        except requests.Timeout:
            raise WeatherAPIError("Network timeout during fallback fetch. Please check connection.")
        except requests.RequestException as e:
            raise WeatherAPIError(f"Fallback fetch failed: {e}")

    def download_icon(self, icon_code: str) -> str:
        """
        Download the weather icon from OpenWeatherMap CDN if not already cached.
        
        Args:
            icon_code (str): Weather icon code (e.g., '01d', '10n').
            
        Returns:
            str: Path to the cached icon PNG file.
        """
        icon_filename = f"{icon_code}.png"
        local_path = os.path.join(self.cache_dir, icon_filename)
        
        if os.path.exists(local_path):
            return local_path
            
        url = ICON_URL_TEMPLATE.format(icon_code)
        try:
            logger.info(f"Downloading icon {icon_code} from {url}...")
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                with open(local_path, "wb") as f:
                    f.write(response.content)
                return local_path
            else:
                logger.error(f"Failed to download icon {icon_code}: status {response.status_code}")
        except Exception as e:
            logger.error(f"Error downloading icon {icon_code}: {e}")
            
        # Return empty or fallback
        return ""

    def reverse_geocode(self, lat: float, lon: float) -> str:
        """
        Reverse geocode coordinates into a readable location name.
        
        Args:
            lat (float): Latitude.
            lon (float): Longitude.
            
        Returns:
            str: Formatting name (e.g. "City, State, Country") or coordinate string.
        """
        if not self.api_key or "api_key_here" in self.api_key or self.api_key.strip() == "":
            return f"{lat:.4f}, {lon:.4f}"
            
        params = {
            "lat": lat,
            "lon": lon,
            "limit": 1,
            "appid": self.api_key
        }
        
        try:
            REVERSE_GEO_API_URL = "http://api.openweathermap.org/geo/1.0/reverse"
            response = requests.get(REVERSE_GEO_API_URL, params=params, timeout=10)
            
            if response.status_code == 429:
                raise WeatherAPIError("API rate limit reached.")
                
            if response.status_code == 200:
                results = response.json()
                if results:
                    item = results[0]
                    name = item.get("name", "")
                    country = item.get("country", "")
                    state = item.get("state", "")
                    
                    label = name
                    if state:
                        label += f", {state}"
                    if country:
                        label += f", {country}"
                    return label
        except Exception as e:
            if isinstance(e, WeatherAPIError):
                raise e
            logger.warning(f"Reverse geocoding failed: {e}")
            
        return f"{lat:.4f}, {lon:.4f}"
