import pandas as pd
import numpy as np

from scipy.optimize import linprog


# ============================================================
# CONFIGURATION
# ============================================================

RENEWABLE_FILE = (
    "dataset/renewable_energy_dataset.csv"
)

WEATHER_FILE = (
    "dataset/df_final.csv"
)


# ============================================================
# 1. LOAD DATA
# ============================================================

renewable_df = pd.read_csv(
    RENEWABLE_FILE
)

weather_df = pd.read_csv(
    WEATHER_FILE
)


weather_df["DATE"] = pd.to_datetime(
    weather_df["DATE"],
    dayfirst=True
)

weather_df = weather_df.sort_values(
    "DATE"
).reset_index(drop=True)


# ============================================================
# 2. GET DELHI SOLAR CAPACITY
# ============================================================

delhi_renewable = renewable_df[
    renewable_df["State"]
    .astype(str)
    .str.strip()
    .str.lower()
    == "delhi"
].copy()


if delhi_renewable.empty:

    raise ValueError(
        "Delhi not found in renewable dataset."
    )


delhi_renewable = (
    delhi_renewable
    .sort_values("Year")
)


latest = delhi_renewable.iloc[-1]


solar_capacity = float(
    latest["Installed - Solar Power"]
)


local_hydro_capacity = float(
    latest["Installed - Small Hydro Power"]
)


# ============================================================
# 3. SELECT LATEST WEATHER
# ============================================================

latest_weather = weather_df.iloc[-1]


selected_date = latest_weather["DATE"]


solar_radiation = float(
    latest_weather["solarradiation"]
)


solar_energy = float(
    latest_weather["solarenergy"]
)


cloud_cover = float(
    latest_weather["cloudcover"]
)


# ============================================================
# 4. CALCULATE SOLAR AVAILABILITY
# ============================================================

# Instead of assigning an arbitrary fixed percentage,
# calculate a relative solar availability factor from
# the observed weather dataset.

radiation_reference = weather_df[
    "solarradiation"
].quantile(0.95)


energy_reference = weather_df[
    "solarenergy"
].quantile(0.95)


if radiation_reference > 0:

    radiation_factor = (
        solar_radiation /
        radiation_reference
    )

else:

    radiation_factor = 0


if energy_reference > 0:

    energy_factor = (
        solar_energy /
        energy_reference
    )

else:

    energy_factor = 0


cloud_factor = (
    1 -
    cloud_cover / 100
)


# Combine independent indicators.
#
# Solar energy is given the highest weight because it
# directly represents observed solar generation potential.

solar_availability = (
    0.50 * energy_factor
    +
    0.30 * radiation_factor
    +
    0.20 * cloud_factor
)


solar_availability = np.clip(
    solar_availability,
    0,
    1
)


usable_solar = (
    solar_capacity *
    solar_availability
)


# ============================================================
# 5. DEMAND
# ============================================================

# This value will be supplied by our LSTM.
#
# For this standalone test we import the existing prediction.

from predict import get_predicted_demand


predicted_demand = float(
    get_predicted_demand()
)


# ============================================================
# 6. HYDRO
# ============================================================

# Delhi has zero LOCAL small-hydro capacity in our
# renewable dataset.
#
# We therefore do NOT invent a local hydro value.
#
# Set this only when we obtain external hydro availability
# data.

external_hydro_available = 0.0


# ============================================================
# 7. GRID CAPACITY
# ============================================================

grid_available = predicted_demand


# ============================================================
# 8. OPTIMIZATION
# ============================================================

# Decision variables:
#
# x0 = Solar
# x1 = External hydro
# x2 = Grid
#
# Requirement:
#
# Solar + Hydro + Grid = Demand


A_eq = [
    [1, 1, 1]
]


b_eq = [
    predicted_demand
]


# Relative planning cost.
#
# Lower value = preferred.
#
# These are optimization weights, NOT electricity prices.

objective = [
    1.0,   # Solar
    2.0,   # Hydro
    5.0    # Grid
]


bounds = [

    (
        0,
        usable_solar
    ),

    (
        0,
        external_hydro_available
    ),

    (
        0,
        grid_available
    )

]


result = linprog(

    c=objective,

    A_eq=A_eq,

    b_eq=b_eq,

    bounds=bounds,

    method="highs"

)


if not result.success:

    raise RuntimeError(
        "Optimization failed: "
        + result.message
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


total_supply = (
    solar_used
    +
    hydro_used
    +
    grid_used
)


# ============================================================
# 9. PERCENTAGES
# ============================================================

solar_percent = (
    solar_used /
    predicted_demand *
    100
)


hydro_percent = (
    hydro_used /
    predicted_demand *
    100
)


grid_percent = (
    grid_used /
    predicted_demand *
    100
)


# ============================================================
# 10. DISPLAY
# ============================================================

print("\n====================================")
print("SMART CITY RESOURCE OPTIMIZER V2")
print("====================================")


print(
    f"\nDate: "
    f"{selected_date.date()}"
)


print(
    f"Predicted Delhi demand: "
    f"{predicted_demand:.2f}"
)


print("\n--- WEATHER / SOLAR ---")


print(
    f"Solar radiation: "
    f"{solar_radiation:.2f}"
)


print(
    f"Solar energy: "
    f"{solar_energy:.2f}"
)


print(
    f"Cloud cover: "
    f"{cloud_cover:.2f}%"
)


print(
    f"Solar availability: "
    f"{solar_availability * 100:.2f}%"
)


print(
    f"Installed solar capacity: "
    f"{solar_capacity:.2f}"
)


print(
    f"Usable solar capacity: "
    f"{usable_solar:.2f}"
)


print("\n--- AVAILABLE RESOURCES ---")


print(
    f"Solar: "
    f"{usable_solar:.2f}"
)


print(
    f"External hydro: "
    f"{external_hydro_available:.2f}"
)


print(
    f"Grid: "
    f"{grid_available:.2f}"
)


print("\n--- OPTIMIZED SUPPLY ---")


print(
    f"Solar: "
    f"{solar_used:.2f} "
    f"({solar_percent:.2f}%)"
)


print(
    f"Hydro: "
    f"{hydro_used:.2f} "
    f"({hydro_percent:.2f}%)"
)


print(
    f"Grid: "
    f"{grid_used:.2f} "
    f"({grid_percent:.2f}%)"
)


print("\n--- VERIFICATION ---")


print(
    f"Total supplied: "
    f"{total_supply:.2f}"
)


print(
    f"Required demand: "
    f"{predicted_demand:.2f}"
)


print(
    f"Difference: "
    f"{abs(total_supply - predicted_demand):.6f}"
)


if abs(
    total_supply - predicted_demand
) < 0.01:

    print(
        "\nOptimization successful!"
    )

else:

    print(
        "\nSupply does not match demand."
    )