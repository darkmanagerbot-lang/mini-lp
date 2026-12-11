import os
VK_TOKEN = os.getenv("VK_TOKEN", "").strip()
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
DEFAULT_PREFIX = os.getenv("DEFAULT_PREFIX", ".")
OWNER_ID = int(os.getenv("OWNER_ID", "0") or 0)
WEATHER_API = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_FORECAST = "https://api.open-meteo.com/v1/forecast"
