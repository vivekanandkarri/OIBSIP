"""
Verification script for Weather Application modules.
Tests conversion and formatting helper logic to ensure correctness.
"""

import sys
import logging
from datetime import datetime, timezone, timedelta

# Configure basic logging to stdout
logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

def test_conversions():
    """Test unit conversion logic in utils/converter.py."""
    logger.info("Testing conversions module...")
    from utils.converter import (
        celsius_to_fahrenheit,
        fahrenheit_to_celsius,
        mps_to_kmh,
        mps_to_mph,
        meters_to_km,
        meters_to_miles,
        bearing_to_compass
    )
    
    # Temp conversions
    assert abs(celsius_to_fahrenheit(0) - 32.0) < 0.001, "0°C should be 32°F"
    assert abs(celsius_to_fahrenheit(100) - 212.0) < 0.001, "100°C should be 212°F"
    assert abs(fahrenheit_to_celsius(32) - 0.0) < 0.001, "32°F should be 0°C"
    
    # Wind speed conversions
    assert abs(mps_to_kmh(10) - 36.0) < 0.001, "10 m/s should be 36 km/h"
    assert abs(mps_to_mph(10) - 22.3694) < 0.01, "10 m/s should be approx 22.37 mph"
    
    # Distance conversions
    assert abs(meters_to_km(1000) - 1.0) < 0.001, "1000m should be 1 km"
    assert abs(meters_to_miles(1609.34) - 1.0) < 0.01, "1609.34m should be approx 1 mile"
    
    # Wind bearing to compass
    assert bearing_to_compass(0) == "N", "0 deg should be N"
    assert bearing_to_compass(90) == "E", "90 deg should be E"
    assert bearing_to_compass(180) == "S", "180 deg should be S"
    assert bearing_to_compass(270) == "W", "270 deg should be W"
    assert bearing_to_compass(45) == "NE", "45 deg should be NE"
    assert bearing_to_compass(225) == "SW", "225 deg should be SW"
    
    logger.info("Conversions module: ALL TESTS PASSED.")

def test_formatting():
    """Test date/time formatting logic in utils/formatter.py."""
    logger.info("Testing formatting module...")
    from utils.formatter import (
        get_local_datetime,
        format_unix_time,
        format_to_weekday,
        format_to_hour,
        format_date_long
    )
    
    # Mock timestamp for UTC 2026-06-08 15:00:00 (Unix: 1780930800)
    # Let's say offset is +5.5 hours (+19800 seconds) -> Local: 2026-06-08 20:30:00
    timestamp = 1780930800
    offset = 19800
    
    dt = get_local_datetime(timestamp, offset)
    assert dt.hour == 20 and dt.minute == 30, "Timezone adjustment error"
    
    time_str = format_unix_time(timestamp, offset, "%H:%M")
    assert time_str == "20:30", f"Expected '20:30', got '{time_str}'"
    
    date_str = format_date_long(timestamp, offset)
    assert "2026" in date_str and "Jun" in date_str, f"Expected long date, got '{date_str}'"
    
    logger.info("Formatting module: ALL TESTS PASSED.")

def main():
    """Run all tests."""
    try:
        test_conversions()
        test_formatting()
        logger.info("=" * 40)
        logger.info("All verification tests passed successfully!")
        logger.info("=" * 40)
        sys.exit(0)
    except AssertionError as e:
        logger.error(f"Assertion failed: {e}")
        sys.exit(1)
    except Exception as e:
        logger.critical(f"Test crashed with error: {e}", exc_info=True)
        sys.exit(2)

if __name__ == "__main__":
    main()
