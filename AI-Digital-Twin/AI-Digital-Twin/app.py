from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS

from predict import get_latest_prediction

import pandas as pd
import numpy as np
from scipy.optimize import linprog
import os

# ============================================================
# FLASK SETUP
# ============================================================

app = Flask(__name__, static_folder=".")
CORS(app)

# ============================================================
# BASE DIRECTORY
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

# ============================================================
# DATA FILES
# ============================================================

WEATHER_FILE = os.path.join(
    BASE_DIR,
    "dataset",
    "df_final.csv"
)

RENEWABLE_FILE = os.path.join(
    BASE_DIR,
    "dataset",
    "renewable_energy_dataset.csv"
)

# ============================================================
# LOAD WEATHER / ENERGY DATA
# ============================================================

weather_df = pd.read_csv(WEATHER_FILE)

weather_df["DATE"] = pd.to_datetime(
    weather_df["DATE"],
    dayfirst=True
)

weather_df = (
    weather_df
    .sort_values("DATE")
    .reset_index(drop=True)
)

# ============================================================
# LOAD RENEWABLE ENERGY DATA
# ============================================================

renewable_df = pd.read_csv(
    RENEWABLE_FILE
)

# ============================================================
# ENERGY OPTIMIZATION
# ============================================================

def calculate_energy_plan():

    # --------------------------------------------------------
    # LSTM PREDICTION
    # --------------------------------------------------------

    prediction = get_latest_prediction()

    actual_demand = float(
        prediction["actual_demand"]
    )

    predicted_demand = float(
        prediction["predicted_demand"]
    )

    prediction_date = prediction["date"]

    # --------------------------------------------------------
    # WEATHER FOR SELECTED DAY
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

        solar_capacity = 0.0

    else:

        delhi = delhi.sort_values("Year")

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
    # OTHER SOURCES
    # --------------------------------------------------------

    hydro_available = 2000.0

    grid_available = predicted_demand


    # --------------------------------------------------------
    # OPTIMIZATION
    # --------------------------------------------------------

    # Lower cost = preferred source
    #
    # Solar = 1
    # Hydro = 2
    # Grid  = 5

    costs = [
        1,
        2,
        5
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


    # --------------------------------------------------------
    # OPTIMAL ENERGY MIX
    # --------------------------------------------------------

    solar_used = float(
        result.x[0]
    )

    hydro_used = float(
        result.x[1]
    )

    grid_used = float(
        result.x[2]
    )


    total_supplied = (
        solar_used
        +
        hydro_used
        +
        grid_used
    )


    # --------------------------------------------------------
    # PERCENTAGES
    # --------------------------------------------------------

    if predicted_demand > 0:

        solar_percentage = (
            solar_used /
            predicted_demand
            * 100
        )

        hydro_percentage = (
            hydro_used /
            predicted_demand
            * 100
        )

        grid_percentage = (
            grid_used /
            predicted_demand
            * 100
        )

    else:

        solar_percentage = 0
        hydro_percentage = 0
        grid_percentage = 0


    renewable_share = (
        solar_percentage +
        hydro_percentage
    )


    # --------------------------------------------------------
    # GRID STRESS
    # --------------------------------------------------------

    grid_stress = (
        grid_percentage
    )


    # --------------------------------------------------------
    # PREDICTION ERROR
    # --------------------------------------------------------

    if actual_demand != 0:

        prediction_error = (
            abs(
                predicted_demand -
                actual_demand
            )
            /
            abs(actual_demand)
            *
            100
        )

    else:

        prediction_error = 0


    # --------------------------------------------------------
    # RETURN EVERYTHING
    # --------------------------------------------------------

    return {

        "date": prediction_date,

        # LSTM
        "actual_demand": round(
            actual_demand,
            2
        ),

        "predicted_demand": round(
            predicted_demand,
            2
        ),

        "prediction_error": round(
            prediction_error,
            2
        ),


        # Renewable
        "solar_available": round(
            solar_available,
            2
        ),

        "solar_used": round(
            solar_used,
            2
        ),

        "hydro_used": round(
            hydro_used,
            2
        ),

        "grid_used": round(
            grid_used,
            2
        ),


        # Percentages
        "solar_percentage": round(
            solar_percentage,
            2
        ),

        "hydro_percentage": round(
            hydro_percentage,
            2
        ),

        "grid_percentage": round(
            grid_percentage,
            2
        ),

        "renewable_share": round(
            renewable_share,
            2
        ),

        "grid_stress": round(
            grid_stress,
            2
        ),


        # Weather
        "solar_radiation": round(
            solar_radiation,
            2
        ),

        "solar_energy": round(
            solar_energy,
            2
        ),

        "cloud_cover": round(
            cloud_cover,
            2
        ),

        "solar_availability": round(
            solar_availability * 100,
            2
        ),


        # Total
        "total_supplied": round(
            total_supplied,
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
# HOME
# ============================================================

@app.route("/")
def home():

    return send_from_directory(
        BASE_DIR,
        "index.html"
    )

# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )