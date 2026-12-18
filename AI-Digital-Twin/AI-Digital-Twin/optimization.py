import pandas as pd
import numpy as np
from scipy.optimize import linprog
from predict import get_predicted_demand


# ============================================================
# 1. PREDICTED ELECTRICITY REQUIREMENT
# ============================================================

# For now this is our test value.
# Later this will come directly from the LSTM.

predicted_demand = get_predicted_demand()


# ============================================================
# 2. LOAD RENEWABLE DATA
# ============================================================

renewable_file = "dataset/renewable_energy_dataset.csv"

renewable_df = pd.read_csv(renewable_file)


# ============================================================
# 3. GET DELHI SOLAR CAPACITY
# ============================================================

delhi = renewable_df[
    renewable_df["State"].astype(str).str.strip().str.lower()
    == "delhi"
]

if delhi.empty:
    raise ValueError("Delhi was not found in renewable dataset.")


delhi = delhi.sort_values("Year")

latest = delhi.iloc[-1]

solar_capacity = float(
    latest["Installed - Solar Power"]
)


# ============================================================
# 4. LOAD WEATHER / POWER DATA
# ============================================================

weather_file = "dataset/df_final.csv"

weather_df = pd.read_csv(weather_file)

weather_df["DATE"] = pd.to_datetime(
    weather_df["DATE"],
    dayfirst=True
)

weather_df = weather_df.sort_values("DATE")


# ============================================================
# 5. SELECT A DAY
# ============================================================

# For now we use the last available day in the dataset.
# Later this can be the date selected by the user.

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


# ============================================================
# 6. CALCULATE SOLAR AVAILABILITY
# ============================================================

# Normalize solar radiation relative to the dataset.
# This tells us how sunny the selected day is compared
# with the other days in our dataset.

max_radiation = weather_df["solarradiation"].max()

if max_radiation > 0:
    radiation_factor = (
        solar_radiation / max_radiation
    )
else:
    radiation_factor = 0


# Cloud cover reduces solar availability.

cloud_factor = 1 - (
    cloud_cover / 100
)


# Combine the two indicators.

solar_availability = (
    radiation_factor * 0.7
    + cloud_factor * 0.3
)


# Keep value between 0 and 1.

solar_availability = np.clip(
    solar_availability,
    0,
    1
)


# Usable solar capacity.

solar_available = (
    solar_capacity * solar_availability
)


# ============================================================
# 7. EXTERNAL HYDRO
# ============================================================

# IMPORTANT:
# This is still a scenario assumption.
#
# Our Delhi renewable dataset reports zero local
# small-hydro capacity.
#
# Therefore hydro is treated as external/grid supply.

external_hydro_capacity = 2000.0


# ============================================================
# 8. GRID CAPACITY
# ============================================================

grid_capacity = predicted_demand


# ============================================================
# 9. DISPLAY INPUT CONDITIONS
# ============================================================

print("==============================")
print("SOLAR AVAILABILITY")
print("==============================")

print(
    f"Selected date: "
    f"{selected_day['DATE'].date()}"
)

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
    f"{solar_available:.2f}"
)


# ============================================================
# 10. OPTIMIZATION
# ============================================================

# Variables:
#
# x[0] = Solar
# x[1] = External Hydro
# x[2] = Grid
#
# Requirement:
#
# Solar + Hydro + Grid = predicted demand


cost = [
    1,   # Solar
    2,   # Hydro
    5    # Grid
]


A_eq = [
    [1, 1, 1]
]

b_eq = [
    predicted_demand
]


bounds = [
    (0, solar_available),
    (0, external_hydro_capacity),
    (0, grid_capacity)
]


# ============================================================
# 11. RUN OPTIMIZATION
# ============================================================

result = linprog(
    c=cost,
    A_eq=A_eq,
    b_eq=b_eq,
    bounds=bounds,
    method="highs"
)


if not result.success:

    print("\nOptimization failed.")

    print(result.message)

    raise SystemExit


# ============================================================
# 12. RESULTS
# ============================================================

solar_used = result.x[0]

hydro_used = result.x[1]

grid_used = result.x[2]


solar_percentage = (
    solar_used / predicted_demand
) * 100

hydro_percentage = (
    hydro_used / predicted_demand
) * 100

grid_percentage = (
    grid_used / predicted_demand
) * 100


print("\n==============================")
print("ENERGY RESOURCE OPTIMIZATION")
print("==============================")


print(
    f"\nRequired electricity: "
    f"{predicted_demand:.2f}"
)


print("\nRecommended energy mix:")


print(
    f"Solar : "
    f"{solar_used:.2f} "
    f"({solar_percentage:.2f}%)"
)


print(
    f"Hydro : "
    f"{hydro_used:.2f} "
    f"({hydro_percentage:.2f}%)"
)


print(
    f"Grid  : "
    f"{grid_used:.2f} "
    f"({grid_percentage:.2f}%)"
)


print("\nVerification:")

print(
    f"Total supplied: "
    f"{solar_used + hydro_used + grid_used:.2f}"
)

print(
    f"Required: "
    f"{predicted_demand:.2f}"
)

print("\nOptimization successful!")