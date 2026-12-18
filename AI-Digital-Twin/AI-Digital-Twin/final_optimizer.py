import pandas as pd
import numpy as np
from scipy.optimize import linprog

from predict import get_predicted_demand


# ============================================================
# FILES
# ============================================================

WEATHER_FILE = "dataset/df_final.csv"
RENEWABLE_FILE = "dataset/renewable_energy_dataset.csv"


# ============================================================
# 1. LOAD DATA
# ============================================================

weather = pd.read_csv(
    WEATHER_FILE
)

renewable = pd.read_csv(
    RENEWABLE_FILE
)

weather["DATE"] = pd.to_datetime(
    weather["DATE"],
    dayfirst=True
)

weather = weather.sort_values(
    "DATE"
).reset_index(drop=True)


# ============================================================
# 2. GET LSTM PREDICTION
# ============================================================

demand = float(
    get_predicted_demand()
)


# ============================================================
# 3. LATEST WEATHER
# ============================================================

day = weather.iloc[-1]

solar_radiation = float(
    day["solarradiation"]
)

solar_energy = float(
    day["solarenergy"]
)

cloud_cover = float(
    day["cloudcover"]
)

precipitation = float(
    day["precip"]
)


# ============================================================
# 4. DELHI RENEWABLE CAPACITY
# ============================================================

delhi = renewable[
    renewable["State"]
    .astype(str)
    .str.strip()
    .str.lower()
    == "delhi"
].copy()

if delhi.empty:
    raise ValueError(
        "Delhi not found in renewable dataset."
    )

delhi = delhi.sort_values("Year")

latest = delhi.iloc[-1]


solar_capacity = float(
    latest["Installed - Solar Power"]
)

wind_capacity = float(
    latest["Installed - Wind Power"]
)

hydro_capacity = float(
    latest["Installed - Small Hydro Power"]
)

biomass_capacity = float(
    latest["Installed - Bio-Mass Power"]
)

waste_capacity = float(
    latest["Installed - Waste to Energy"]
)


# ============================================================
# 5. SOLAR AVAILABILITY
# ============================================================

solar_energy_ref = weather[
    "solarenergy"
].quantile(0.95)

solar_radiation_ref = weather[
    "solarradiation"
].quantile(0.95)


energy_factor = (
    solar_energy / solar_energy_ref
    if solar_energy_ref > 0
    else 0
)

radiation_factor = (
    solar_radiation / solar_radiation_ref
    if solar_radiation_ref > 0
    else 0
)

cloud_factor = (
    1 - cloud_cover / 100
)


solar_factor = np.clip(
    (
        0.50 * energy_factor
        +
        0.30 * radiation_factor
        +
        0.20 * cloud_factor
    ),
    0,
    1
)


usable_solar = (
    solar_capacity * solar_factor
)


# ============================================================
# 6. OTHER RENEWABLES
# ============================================================

# These are installed capacities from the dataset.
# They are only usable in the optimizer if their capacity
# is greater than zero.

usable_wind = max(
    wind_capacity,
    0
)

usable_hydro = max(
    hydro_capacity,
    0
)

usable_biomass = max(
    biomass_capacity,
    0
)

usable_waste = max(
    waste_capacity,
    0
)


# ============================================================
# 7. EXTERNAL HYDRO SCENARIO
# ============================================================

# IMPORTANT:
# This is an explicit scenario parameter.
#
# It is NOT claimed to be measured Delhi hydro generation.
#
# Change this when a real external-hydro availability dataset
# is obtained.

external_hydro = 2000.0


usable_hydro_total = (
    usable_hydro
    +
    external_hydro
)


# ============================================================
# 8. GRID
# ============================================================

grid_capacity = demand


# ============================================================
# 9. RESOURCE TABLE
# ============================================================

resources = [

    ("Solar", usable_solar, 1.0),

    ("Wind", usable_wind, 1.5),

    ("Hydro", usable_hydro_total, 2.0),

    ("Biomass", usable_biomass, 3.0),

    ("Waste-to-Energy", usable_waste, 3.5),

    ("Grid", grid_capacity, 5.0)

]


print("\n======================================")
print("FINAL ENERGY RESOURCE OPTIMIZER")
print("======================================")


print(
    f"\nPredicted demand: "
    f"{demand:.2f}"
)


print(
    f"Date: "
    f"{day['DATE'].date()}"
)


print("\nWeather:")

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
    f"Precipitation: "
    f"{precipitation:.2f}"
)


print("\nResource capacities:")

for name, capacity, cost in resources:

    print(
        f"{name:18s}: "
        f"{capacity:.2f}"
    )


# ============================================================
# 10. BUILD OPTIMIZATION ARRAYS
# ============================================================

names = []

capacities = []

costs = []


for name, capacity, cost in resources:

    names.append(name)

    capacities.append(
        max(float(capacity), 0)
    )

    costs.append(cost)


# ============================================================
# 11. OPTIMIZATION
# ============================================================

# x_i = amount supplied by resource i
#
# Objective:
# Minimize total planning cost
#
# Constraint:
# Sum of all supplied electricity = demand

A_eq = [
    [1] * len(resources)
]

b_eq = [
    demand
]


bounds = [
    (0, capacities[i])
    for i in range(
        len(resources)
    )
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
        "Optimization failed: "
        +
        result.message
    )


# ============================================================
# 12. RESULTS
# ============================================================

print("\n======================================")
print("OPTIMIZED ENERGY MIX")
print("======================================")


total = 0


for i, name in enumerate(names):

    amount = float(
        result.x[i]
    )

    percentage = (
        amount /
        demand *
        100
        if demand > 0
        else 0
    )

    total += amount

    print(
        f"{name:18s}: "
        f"{amount:10.2f} "
        f"({percentage:6.2f}%)"
    )


# ============================================================
# 13. VALIDATION
# ============================================================

difference = abs(
    total - demand
)


print("\n======================================")
print("VALIDATION")
print("======================================")


print(
    f"Required demand : "
    f"{demand:.2f}"
)

print(
    f"Total supplied  : "
    f"{total:.2f}"
)

print(
    f"Difference      : "
    f"{difference:.6f}"
)


if difference < 0.01:

    print(
        "\nOptimization successful!"
    )

else:

    print(
        "\nWARNING: supply does not "
        "match demand."
    )


# ============================================================
# 14. SAVE RESULT
# ============================================================

output = pd.DataFrame({

    "resource": names,

    "available": capacities,

    "allocated": result.x,

    "percentage": (

        np.array(result.x)
        /
        demand
        *
        100

    )

})


output.to_csv(
    "dataset/final_energy_mix.csv",
    index=False
)


print(
    "\nSaved:"
)

print(
    "dataset/final_energy_mix.csv"
)