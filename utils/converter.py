"""
Unit conversion utilities for the Weather Application.
Handles conversions for temperatures, wind speeds, distances, and compass bearings.
"""

def celsius_to_fahrenheit(celsius: float) -> float:
    """Convert Celsius to Fahrenheit."""
    return (celsius * 9 / 5) + 32

def fahrenheit_to_celsius(fahrenheit: float) -> float:
    """Convert Fahrenheit to Celsius."""
    return (fahrenheit - 32) * 5 / 9

def mps_to_kmh(mps: float) -> float:
    """Convert meters per second to kilometers per hour."""
    return mps * 3.6

def mps_to_mph(mps: float) -> float:
    """Convert meters per second to miles per hour."""
    return mps * 2.23694

def meters_to_km(meters: float) -> float:
    """Convert meters to kilometers."""
    return meters / 1000.0

def meters_to_miles(meters: float) -> float:
    """Convert meters to miles."""
    return meters * 0.000621371

def bearing_to_compass(degrees: float) -> str:
    """
    Convert a wind bearing degree (0-360) into a compass direction string.
    
    Args:
        degrees (float): Wind direction in degrees.
        
    Returns:
        str: Compass direction (e.g., N, NE, E, SE, S, SW, W, NW).
    """
    # Normalize degrees to 0-360 range just in case
    deg = degrees % 360
    directions = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
                  "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    index = int((deg + 11.25) / 22.5) % 16
    return directions[index]
