import json
import math
import os
from datetime import datetime, timedelta

import pandas as pd


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "energy_dataset.csv")
JS_PATH = os.path.join(BASE_DIR, "data", "project_data.js")
LEGACY_JS_PATH = os.path.join(BASE_DIR, "data", "project-data.js")


def generate_synthetic_dataset() -> pd.DataFrame:
    start_date = datetime(2024, 1, 1)
    rows = []

    for idx in range(120):
        date = start_date + timedelta(days=idx)
        seasonal = math.sin((idx / 30.0) + 1.2)
        weekly = math.sin((idx / 7.0) + 0.5)
        temperature = 30 + 8 * seasonal + 2 * weekly
        humidity = 52 + 18 * math.cos((idx / 22.0) + 1.8)
        solar = max(5, 220 + 140 * math.sin((idx / 18.0) + 0.9))
        demand = 3600 + 280 * seasonal + 360 * weekly + (temperature - 25) * 55

        rows.append({
            "DATE": date.strftime("%d-%m-%Y"),
            "POWER_DEMAND": round(demand, 2),
            "temp": round(temperature, 2),
            "tempmax": round(temperature + 4, 2),
            "tempmin": round(max(10, temperature - 6), 2),
            "humidity": round(humidity, 2),
            "precip": round(max(0, 15 + 8 * math.sin(idx / 10.0)), 2),
            "windspeed": round(8 + 6 * math.sin(idx / 11.0), 2),
            "solarradiation": round(solar, 2),
            "solarenergy": round(solar * 0.78, 2),
            "uvindex": round(5 + 4 * math.sin(idx / 16.0 + 1.3), 2),
            "cloudcover": round(40 + 30 * math.cos(idx / 13.0), 2),
            "conditions": "clear" if solar > 150 else "cloudy"
        })

    return pd.DataFrame(rows)


# Load or generate a dataset
if os.path.exists(CSV_PATH):
    df = pd.read_csv(CSV_PATH)
else:
    df = generate_synthetic_dataset()
    df.to_csv(CSV_PATH, index=False)

# Standardize date
if "DATE" in df.columns:
    df["DATE"] = pd.to_datetime(df["DATE"], dayfirst=True, errors="coerce")
    df = df.sort_values("DATE").dropna(subset=["DATE"]).reset_index(drop=True)

# Keep only columns used by the app
columns = [
    "DATE", "POWER_DEMAND", "temp", "tempmax", "tempmin", "humidity",
    "precip", "windspeed", "solarradiation", "solarenergy", "uvindex",
    "cloudcover", "conditions"
]
available_columns = [column for column in columns if column in df.columns]
history = df[available_columns].copy()
history["DATE"] = history["DATE"].dt.strftime("%Y-%m-%d")
history = history.where(pd.notnull(history), None)

summary = {
    "latestDemand": float(df["POWER_DEMAND"].iloc[-1]),
    "peakDemand": float(df["POWER_DEMAND"].max()),
    "averageDemand": float(df["POWER_DEMAND"].mean()),
    "latestTemperature": float(df["temp"].iloc[-1]),
    "latestHumidity": float(df["humidity"].iloc[-1]),
    "latestSolarEnergy": float(df["solarenergy"].iloc[-1]),
    "latestDate": df["DATE"].iloc[-1].strftime("%Y-%m-%d"),
    "dateStart": df["DATE"].min().strftime("%Y-%m-%d"),
    "dateEnd": df["DATE"].max().strftime("%Y-%m-%d"),
    "records": len(df)
}

output = {
    "summary": summary,
    "energyHistory": history.to_dict(orient="records"),
    "cities": [],
    "zones": []
}

for path in (JS_PATH, LEGACY_JS_PATH):
    with open(path, "w", encoding="utf-8") as file:
        file.write("window.PROJECT_DATA = ")
        file.write(json.dumps(output, ensure_ascii=False))
        file.write(";")

print(f"project data generated successfully: {JS_PATH}")