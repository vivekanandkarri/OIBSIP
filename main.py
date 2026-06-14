"""
Weather Application Entry Point.
Initializes the main window using ttkbootstrap (with dark mode) and runs the Tkinter mainloop.
"""

import os
import sys
import logging
import tkinter as tk

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def setup_env_template(app_dir: str):
    """Create a default .env file template if it doesn't exist."""
    env_path = os.path.join(app_dir, ".env")
    if not os.path.exists(env_path):
        try:
            with open(env_path, "w", encoding="utf-8") as f:
                f.write("# OpenWeatherMap API Key (Get one from https://openweathermap.org/api)\n")
                f.write("API_KEY=your_openweathermap_api_key_here\n")
            logger.info("Created template .env file. Please update it with your OpenWeatherMap API key.")
        except Exception as e:
            logger.error(f"Failed to create template .env file: {e}")

def main():
    """Bootstrap and run the GUI application."""
    app_dir = os.path.dirname(os.path.abspath(__file__))
    setup_env_template(app_dir)
    
    # Initialize UI window
    # Try using ttkbootstrap for modern CSS-like styling
    try:
        import ttkbootstrap as tb
        logger.info("Initializing application using ttkbootstrap styles.")
        # Create themed window (using modern dark mode theme 'superhero')
        root = tb.Window(
            title="Antigravity Weather",
            themename="superhero",
            size=(950, 720),
            resizable=(False, False)
        )
    except ImportError:
        logger.warning("ttkbootstrap package not found. Falling back to standard Tkinter and TTK widgets.")
        root = tk.Tk()
        root.title("Antigravity Weather")
        root.geometry("950x720")
        
    # Import and start WeatherApp
    # Imports are placed inside main() after tk environment boots to prevent circular/early tk reference issues
    from gui.app import WeatherApp
    
    try:
        app = WeatherApp(root)
        
        # Configure window close handler
        root.protocol("WM_DELETE_WINDOW", app.on_close)
        
        logger.info("App loop starting.")
        root.mainloop()
        logger.info("App loop terminated.")
        
    except Exception as e:
        logger.critical(f"Critical application error: {e}", exc_info=True)
        # Show standard tk message dialog if root already initialized
        try:
            from tkinter import messagebox
            messagebox.showerror("Critical Application Error", f"The application could not start:\n\n{e}")
        except Exception:
            pass

if __name__ == "__main__":
    main()
