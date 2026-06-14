# Antigravity Weather App

A fully functional, modern, and beautiful desktop weather application built in Python using **Tkinter** and styled with **ttkbootstrap** (featuring the premium 'superhero' dark theme). The application fetches real-time data from **OpenWeatherMap** (supporting One Call API 3.0 with standard fallbacks) and geolocates coordinates via IP using **geocoder**.

---

## 🛠️ Features

1. **Auto-Location Detection**: Auto-detects your location via IP-based geolocation when you launch the app or click **Use My Location**.
2. **Interactive Search**: Search for weather by city name, state, country code, ZIP code, or GPS coordinates.
3. **Current Weather Conditions**: Displays temperature, feels-like, wind speed + direction compass, humidity, visibility, pressure, and sunrise/sunset times.
4. **24-Hour Forecast**: Scrollable horizontal strip showing time, temperature, weather icons, and rain probabilities.
5. **7-Day Forecast Grid**: Clear vertical breakdown of high/low temperatures, descriptions, and weekdays, highlighting **Today** with a custom visual border.
6. **Celsius ↔ Fahrenheit Toggle**: Instantly re-renders all panels (current, hourly, and daily) between metric and imperial scales *without making any new network requests*.
7. **Threaded Data Queries**: API requests run on background threads, keeping the user interface completely fluid and non-blocking.
8. **Smart Caching & Offline Mode**: Saves the last successful query. On launch, the cached data is instantly displayed while fresh data is retrieved in the background.

---

## 📁 Project Structure

```
weather_app/
├── main.py               # Entry point
├── gui/
│   ├── app.py            # Main window class (orchestrates UI and threads)
│   ├── current_panel.py  # Current conditions widget
│   ├── hourly_panel.py   # Hourly 24-hour horizontal scroll strip
│   └── daily_panel.py    # 7-day daily forecast list
├── api/
│   ├── weather_api.py    # OpenWeatherMap API requests (with 3-hour fallback)
│   └── location.py       # IP geolocation client (with offline fallback)
├── utils/
│   ├── converter.py      # Temperature, wind, and bearing converters
│   ├── cache.py          # Read/write local JSON configurations
│   └── formatter.py      # Unix time and date formatting with offset
├── assets/
│   └── icons/            # Weather PNG icon cache (downloaded dynamically)
├── .env                  # API Key configuration file (gitignored)
└── requirements.txt      # Dependency list
```

---

## 🚀 Setup & Installation

### 1. Prerequisites
You need **Python 3.10+** installed on your system. 

*If Python is not installed on your system, you can use the helper script inside the project folder to install it silently for the current user:*
```powershell
powershell -ExecutionPolicy Bypass -File install_python.ps1
```
*(This script will download and set up Python 3.11 with Tkinter and pip configured).*

### 2. Install Dependencies
Navigate to the `weather_app` directory and install the required libraries:
```bash
pip install -r requirements.txt
```

### 3. API Key Setup
1. Register for a free account at [OpenWeatherMap API](https://openweathermap.org/api).
2. Go to the **API keys** section in your dashboard and generate/copy your key.
3. Open or create the `.env` file in the root of the project directory and enter your key:
```env
API_KEY=your_openweathermap_api_key_here
```

*Note: The app is designed to work with both **One Call API 3.0** subscription keys and standard free tier keys (by automatically falling back to Current + 5-Day/3-Hour APIs if One Call is unauthorized).*

### 4. Running the App
To launch the desktop application, run:
```bash
python main.py
```

---

## ⚙️ How It Works (Behind the Scenes)

- **UI Thread Safety**: Tkinter is not thread-safe. All network requests (Resolving location, fetching weather data, and downloading weather icons) run on background threads. When they finish, they pass their results back to the main GUI thread using Tkinter's `.after()` callback method.
- **Dynamic Unit Toggling**: When you click the unit toggle button, the app does not run another API request. It runs mathematical conversion functions on the current weather dataset and updates the display widgets instantly.
- **Cached Loading**: On start, the app loads `weather_cache.json` if it exists, immediately showing the user the last seen weather conditions, and launches a background thread to update the data in the background, giving a seamless, zero-load-time feel.
