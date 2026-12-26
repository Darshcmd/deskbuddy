"""The tablet's weather, fetched by this Mac: one small download a day (forecast and air quality, about 10 KB), kept on disk.
The page picks the current hour out of it, so nothing is fetched again until tomorrow or until the place changes."""
import json
import os
import threading
import time
from urllib.request import urlopen

FORECAST = ("https://api.open-meteo.com/v1/forecast?latitude={}&longitude={}&hourly=temperature_2m,apparent_temperature,weather_code,"
            "precipitation_probability,is_day&daily=temperature_2m_max,temperature_2m_min,sunrise,sunset&timezone=auto&forecast_days=2")
AIR = "https://air-quality-api.open-meteo.com/v1/air-quality?latitude={}&longitude={}&hourly=us_aqi&timezone=auto&forecast_days=2"
RETRY = 1800  # seconds between tries while there is no internet


class Weather:
    def __init__(self, path):
        self.path, self.lock, self.tried, self.tried_place = path, threading.Lock(), 0.0, None
        try:
            with open(path, encoding="utf-8") as f:
                self.data = json.load(f)
        except (OSError, ValueError):
            self.data = {}

    @staticmethod
    def fetch(url):
        with urlopen(url, timeout=12) as r:
            return json.loads(r.read(200_000))

    def get(self, lat, lon):
        lat, lon = round(float(lat), 2), round(float(lon), 2)
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("no such place")
        place, today = f"{lat},{lon}", time.strftime("%Y-%m-%d")
        with self.lock:
            if self.data.get("place") == place and self.data.get("day") == today:
                return self.data
            if self.tried_place == place and time.monotonic() - self.tried < RETRY:
                return self.data if self.data.get("place") == place else {}
            self.tried, self.tried_place = time.monotonic(), place
            try:
                data = {"place": place, "day": today, "weather": self.fetch(FORECAST.format(lat, lon)), "air": None}
            except (OSError, ValueError) as e:
                print("weather:", type(e).__name__, flush=True)
                return self.data if self.data.get("place") == place else {}
            try:
                data["air"] = self.fetch(AIR.format(lat, lon))
            except (OSError, ValueError):
                pass
            print("weather: fetched for today", flush=True)
            self.data = data
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f)
            os.replace(tmp, self.path)
            return data
