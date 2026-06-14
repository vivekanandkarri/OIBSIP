"""
Verify coordinates parsing, reverse geocoding fallback, and rate limit checks.
"""
import re
import unittest
from unittest.mock import patch, MagicMock
from api.weather_api import WeatherAPI, WeatherAPIError

class TestWeatherAppEnhancements(unittest.TestCase):
    
    def test_coordinates_regex(self):
        # Regex used in gui/app.py
        pattern = r"^\s*([+-]?\d+(?:\.\d+)?)\s*[\s,]\s*([+-]?\d+(?:\.\d+)?)\s*$"
        
        # Valid cases
        valid_queries = [
            "40.7128, -74.0060",
            "  40.7128,   -74.0060  ",
            "-33.8688 151.2093",
            "+12.34, +56.78",
            "90, 180",
            "-90, -180"
        ]
        for query in valid_queries:
            match = re.match(pattern, query)
            self.assertIsNotNone(match, f"Failed to match: {query}")
            lat = float(match.group(1))
            lon = float(match.group(2))
            self.assertTrue(-90 <= lat <= 90)
            self.assertTrue(-180 <= lon <= 180)
            
        # Invalid cases
        invalid_queries = [
            "New York",
            "40.7128, -74.0060, 100",
            "abc, def",
            "40.7128a, -74.0060",
        ]
        for query in invalid_queries:
            match = re.match(pattern, query)
            self.assertIsNone(match, f"Should not match: {query}")

    @patch('requests.get')
    def test_rate_limit_checks(self, mock_get):
        # Mock requests.get to return status 429
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_get.return_value = mock_response
        
        api = WeatherAPI(api_key="dummy_key", cache_dir="dummy_cache")
        
        # Test resolve_location raises rate limit error
        with self.assertRaises(WeatherAPIError) as ctx:
            api.resolve_location("London")
        self.assertIn("rate limit", str(ctx.exception).lower())
        
        # Test fetch_weather raises rate limit error
        with self.assertRaises(WeatherAPIError) as ctx:
            api.fetch_weather(40.7128, -74.0060, "New York")
        self.assertIn("rate limit", str(ctx.exception).lower())

    @patch('requests.get')
    def test_reverse_geocode_success(self, mock_get):
        # Mock successful reverse geocoding response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {
                "name": "Tokyo",
                "country": "JP",
                "state": "Tokyo Prefecture"
            }
        ]
        mock_get.return_value = mock_response
        
        api = WeatherAPI(api_key="dummy_key", cache_dir="dummy_cache")
        res = api.reverse_geocode(35.6762, 139.6503)
        self.assertEqual(res, "Tokyo, Tokyo Prefecture, JP")

    @patch('requests.get')
    def test_reverse_geocode_fallback(self, mock_get):
        # Mock connection error / failure
        mock_get.side_effect = Exception("Connection refused")
        
        api = WeatherAPI(api_key="dummy_key", cache_dir="dummy_cache")
        res = api.reverse_geocode(35.6762, 139.6503)
        # Should fallback to coordinate representation
        self.assertEqual(res, "35.6762, 139.6503")

if __name__ == '__main__':
    unittest.main()
