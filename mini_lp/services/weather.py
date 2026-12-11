import requests
from mini_lp.config import WEATHER_API, WEATHER_FORECAST
def get_weather(city):
    g=requests.get(WEATHER_API,params={"name":city,"count":1,"language":"ru","format":"json"},timeout=10).json()
    if not g.get("results"): return "Город не найден."
    p=g["results"][0]
    d=requests.get(WEATHER_FORECAST,params={"latitude":p["latitude"],"longitude":p["longitude"],"current":"temperature_2m,relative_humidity_2m,wind_speed_10m","timezone":"auto"},timeout=10).json()
    c=d.get("current",{})
    return f"🌤 {p['name']}: {c.get('temperature_2m','—')}°C\nВлажность: {c.get('relative_humidity_2m','—')}%\nВетер: {c.get('wind_speed_10m','—')} км/ч"
