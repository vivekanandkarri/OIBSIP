"""
Location services for the Weather Application.
Auto-detects the user's location via IP address, falling back to a default city if offline or blocked.
"""

import logging
from typing import Dict, Any

# Configure logging
logger = logging.getLogger(__name__)

# Fallback default location (New York City)
FALLBACK_LOCATION = {
    "lat": 40.7128,
    "lon": -74.0060,
    "city": "New York",
    "country": "US",
    "is_fallback": True
}

def get_auto_location() -> Dict[str, Any]:
    """
    Attempt to auto-detect the user's location via IP-based geolocation.
    
    Returns:
        Dict[str, Any]: Dictionary containing lat, lon, city, country, and a status flag.
    """
    try:
        import geocoder
        # Query IP-based location
        g = geocoder.ip('me')
        
        if g.ok and g.latlng:
            lat, lon = g.latlng
            # Parse city and country, with fallbacks if missing
            city = g.city if g.city else "Detected Location"
            country = g.country if g.country else ""
            
            logger.info(f"Auto-detected location: {city}, {country} ({lat}, {lon})")
            return {
                "lat": float(lat),
                "lon": float(lon),
                "city": city,
                "country": country,
                "is_fallback": False
            }
        else:
            logger.warning("Geocoder returned non-OK status or missing coordinates. Using fallback location.")
    except Exception as e:
        logger.error(f"Error auto-detecting location: {e}. Using fallback location.")
        
    return FALLBACK_LOCATION.copy()
