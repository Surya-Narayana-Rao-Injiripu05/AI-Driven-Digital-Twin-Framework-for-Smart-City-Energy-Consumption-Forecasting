from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS

from predict import get_predicted_demand

import pandas as pd
import numpy as np

from scipy.optimize import linprog


# ============================================================
# FLASK APP
# ============================================================

app = Flask(
    __name__,
    static_folder="."
)

CORS(app)


# ============================================================
# LOAD WEATHER DATA
# ============================================================

weather_df = pd.read_csv(
    "dataset/df_final.csv"
)

weather_df["DATE"] = pd.to_datetime(
    weather_df["DATE"],
    dayfirst=True
)

weather_df = weather_df.sort_values(
    "DATE"
).reset_index(drop=True)


# ============================================================
# LOAD RENEWABLE DATA
# ============================================================

renewable_df = pd.read_csv(
    "dataset/renewable_energy_dataset.csv"
)


# ============================================================
# RESOURCE CALCULATION
# ============================================================

def calculate_energy_plan():

    # --------------------------------------------------------
    # LSTM PREDICTION
    # --------------------------------------------------------

    predicted_demand = float(
        get_predicted_demand()
    )


    # --------------------------------------------------------
    # LATEST WEATHER
    # --------------------------------------------------------

    selected_day = weather_df.iloc[-1]

    solar_radiation = float(
        selected_day["solarradiation"]
    )

    solar_energy = float(
        selected_day["solarenergy"]
    )

    cloud_cover = float(
        selected_day["cloudcover"]
    )


    # --------------------------------------------------------
    # DELHI SOLAR CAPACITY
    # --------------------------------------------------------

    delhi = renewable_df[
        renewable_df["State"]
        .astype(str)
        .str.strip()
        .str.lower()
        == "delhi"
    ]

    if delhi.empty:

        solar_capacity = 0

    else:

        delhi = delhi.sort_values(
            "Year"
        )

        latest = delhi.iloc[-1]

        solar_capacity = float(
            latest["Installed - Solar Power"]
        )


    # --------------------------------------------------------
    # SOLAR AVAILABILITY
    # --------------------------------------------------------

    max_radiation = float(
        weather_df["solarradiation"].max()
    )

    if max_radiation > 0:

        radiation_factor = (
            solar_radiation /
            max_radiation
        )

    else:

        radiation_factor = 0


    cloud_factor = (
        1 -
        cloud_cover / 100
    )


    solar_availability = (
        radiation_factor * 0.7
        +
        cloud_factor * 0.3
    )


    solar_availability = np.clip(
        solar_availability,
        0,
        1
    )


    solar_available = (
        solar_capacity *
        solar_availability
    )


    # --------------------------------------------------------
    # HYDRO
    # --------------------------------------------------------

    # Current prototype assumption.
    # We will replace this with the real resource dataset
    # later.

    hydro_available = 2000.0


    # --------------------------------------------------------
    # GRID
    # --------------------------------------------------------

    grid_available = predicted_demand


    # --------------------------------------------------------
    # OPTIMIZATION
    # --------------------------------------------------------

    costs = [
        1,  # Solar
        2,  # Hydro
        5   # Grid
    ]


    A_eq = [
        [1, 1, 1]
    ]


    b_eq = [
        predicted_demand
    ]


    bounds = [
        (0, solar_available),
        (0, hydro_available),
        (0, grid_available)
    ]


    result = linprog(
        c=costs,
        A_eq=A_eq,
        b_eq=b_eq,
        bounds=bounds,
        method="highs"
    )


    if not result.success:

        raise RuntimeError(
            result.message
        )


    solar_used = float(
        result.x[0]
    )

    hydro_used = float(
        result.x[1]
    )

    grid_used = float(
        result.x[2]
    )


    total = (
        solar_used
        +
        hydro_used
        +
        grid_used
    )


    return {

        "date":
            selected_day["DATE"].strftime(
                "%Y-%m-%d"
            ),

        "predicted_demand":
            round(
                predicted_demand,
                2
            ),

        "solar_available":
            round(
                solar_available,
                2
            ),

        "solar_used":
            round(
                solar_used,
                2
            ),

        "hydro_used":
            round(
                hydro_used,
                2
            ),

        "grid_used":
            round(
                grid_used,
                2
            ),

        "solar_percentage":
            round(
                solar_used /
                predicted_demand *
                100,
                2
            ),

        "hydro_percentage":
            round(
                hydro_used /
                predicted_demand *
                100,
                2
            ),

        "grid_percentage":
            round(
                grid_used /
                predicted_demand *
                100,
                2
            ),

        "solar_radiation":
            round(
                solar_radiation,
                2
            ),

        "solar_energy":
            round(
                solar_energy,
                2
            ),

        "cloud_cover":
            round(
                cloud_cover,
                2
            ),

        "solar_availability":
            round(
                solar_availability * 100,
                2
            ),

        "total_supplied":
            round(
                total,
                2
            )
    }


# ============================================================
# API
# ============================================================

@app.route("/api/energy-state")
def energy_state():

    try:

        data = calculate_energy_plan()

        return jsonify({
            "success": True,
            "data": data
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


# ============================================================
# FRONTEND
# ============================================================

@app.route("/")
def home():

    return send_from_directory(
        ".",
        "index.html"
    )


# ============================================================
# RUN SERVER
# ============================================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )