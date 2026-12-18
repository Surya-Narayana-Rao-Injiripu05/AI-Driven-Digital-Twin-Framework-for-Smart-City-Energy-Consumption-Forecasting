import pandas as pd
import numpy as np
from scipy.optimize import linprog

from predict import get_predicted_demand


# ============================================================
# FILES
# ============================================================

WEATHER_FILE = "dataset/df_final.csv"
RENEWABLE_FILE = "dataset/renewable_energy_dataset.csv"
HYDRO_FILE = "dataset/hydro_dataset_cleaned.csv"


# ============================================================
# PLANNING ASSUMPTION
# ============================================================

# The hydro dataset contains state/region-level historical
# hydro generation. It does NOT provide real-time power flow
# specifically available to Delhi.
#
# Therefore we use an explicit planning assumption.
#
# 20% means:
# "Assume 20% of the estimated external hydro resource
# can be allocated toward Delhi."
#
# This is NOT a measured Delhi value.

DELHI_HYDRO_ALLOCATION = 0.20


# ============================================================
# 1. LOAD DATA
# ============================================================

print("\nLoading datasets...")

weather = pd.read_csv(
    WEATHER_FILE
)

renewable = pd.read_csv(
    RENEWABLE_FILE
)

hydro = pd.read_csv(
    HYDRO_FILE
)


# ============================================================
# 2. CLEAN WEATHER DATA
# ============================================================

weather["DATE"] = pd.to_datetime(
    weather["DATE"],
    dayfirst=True,
    errors="coerce"
)

weather = weather.dropna(
    subset=["DATE"]
)

weather = weather.sort_values(
    "DATE"
).reset_index(drop=True)


# ============================================================
# 3. GET LSTM PREDICTION
# ============================================================

predicted_demand = float(
    get_predicted_demand()
)


if predicted_demand <= 0:

    raise ValueError(
        "LSTM returned an invalid demand value."
    )


# ============================================================
# 4. GET LATEST WEATHER
# ============================================================

latest_weather = weather.iloc[-1]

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

precipitation = float(
    latest_weather["precip"]
)


# ============================================================
# 5. GET DELHI RENEWABLE CAPACITY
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
        "Delhi was not found in renewable dataset."
    )


delhi["Year"] = pd.to_numeric(
    delhi["Year"],
    errors="coerce"
)

delhi = delhi.dropna(
    subset=["Year"]
)

delhi = delhi.sort_values(
    "Year"
)


latest_delhi = delhi.iloc[-1]


def get_capacity(
    row,
    column
):

    value = pd.to_numeric(
        row[column],
        errors="coerce"
    )

    if pd.isna(value):
        return 0.0

    return max(
        float(value),
        0.0
    )


solar_capacity = get_capacity(
    latest_delhi,
    "Installed - Solar Power"
)


wind_capacity = get_capacity(
    latest_delhi,
    "Installed - Wind Power"
)


biomass_capacity = get_capacity(
    latest_delhi,
    "Installed - Bio-Mass Power"
)


waste_capacity = get_capacity(
    latest_delhi,
    "Installed - Waste to Energy"
)


local_hydro_capacity = get_capacity(
    latest_delhi,
    "Installed - Small Hydro Power"
)


# ============================================================
# 6. SOLAR AVAILABILITY
# ============================================================

weather_solar_energy = pd.to_numeric(
    weather["solarenergy"],
    errors="coerce"
)

weather_solar_radiation = pd.to_numeric(
    weather["solarradiation"],
    errors="coerce"
)


solar_energy_reference = (
    weather_solar_energy
    .quantile(0.95)
)


solar_radiation_reference = (
    weather_solar_radiation
    .quantile(0.95)
)


if (
    solar_energy_reference > 0
    and not pd.isna(solar_energy_reference)
):

    energy_factor = (
        solar_energy /
        solar_energy_reference
    )

else:

    energy_factor = 0.0


if (
    solar_radiation_reference > 0
    and not pd.isna(solar_radiation_reference)
):

    radiation_factor = (
        solar_radiation /
        solar_radiation_reference
    )

else:

    radiation_factor = 0.0


# Cloud factor

cloud_factor = (
    1.0 -
    cloud_cover / 100.0
)


# Keep individual factors between 0 and 1

energy_factor = np.clip(
    energy_factor,
    0,
    1
)

radiation_factor = np.clip(
    radiation_factor,
    0,
    1
)

cloud_factor = np.clip(
    cloud_factor,
    0,
    1
)


# Combined estimated solar availability

solar_availability = (

    0.50 * energy_factor

    +

    0.30 * radiation_factor

    +

    0.20 * cloud_factor

)


solar_availability = float(
    np.clip(
        solar_availability,
        0,
        1
    )
)


# Usable solar capacity for this day

usable_solar = (
    solar_capacity *
    solar_availability
)


# ============================================================
# 7. HYDRO DATA
# ============================================================

# Convert hydro dataset columns to numeric.

hydro_capacity_column = (
    "monitored_capacity_mw"
)

hydro["monitored_capacity_mw"] = (
    pd.to_numeric(
        hydro[hydro_capacity_column],
        errors="coerce"
    )
)


hydro_year_columns = [

    "generation_2018_19_gwh",
    "generation_2017_18_gwh",
    "generation_2016_17_gwh",
    "generation_2015_16_gwh",
    "generation_2014_15_gwh"

]


for column in hydro_year_columns:

    hydro[column] = pd.to_numeric(
        hydro[column],
        errors="coerce"
    )


# ============================================================
# 8. CALCULATE HISTORICAL HYDRO CAPACITY FACTORS
# ============================================================

for column in hydro_year_columns:

    # Generation is given in GWh.
    #
    # Convert:
    #
    # GWh × 1000 = MWh

    generation_mwh = (
        hydro[column] *
        1000.0
    )


    # Theoretical annual production:
    #
    # MW × 8760 hours

    theoretical_mwh = (

        hydro[
            "monitored_capacity_mw"
        ]

        *

        8760.0

    )


    hydro[
        column +
        "_capacity_factor"
    ] = np.where(

        theoretical_mwh > 0,

        generation_mwh /
        theoretical_mwh,

        np.nan

    )


# ============================================================
# 9. HISTORICAL MEDIAN CAPACITY FACTOR
# ============================================================

capacity_factor_columns = [

    column +
    "_capacity_factor"

    for column in hydro_year_columns

]


hydro[
    "historical_median_capacity_factor"
] = hydro[
    capacity_factor_columns
].median(
    axis=1
)


# Remove impossible values

hydro[
    "historical_median_capacity_factor"
] = np.clip(

    hydro[
        "historical_median_capacity_factor"
    ],

    0,

    1

)


# ============================================================
# 10. ESTIMATED AVERAGE HYDRO GENERATION
# ============================================================

hydro[
    "estimated_average_generation_mw"
] = (

    hydro[
        "monitored_capacity_mw"
    ]

    *

    hydro[
        "historical_median_capacity_factor"
    ]

)


# Remove invalid rows

hydro["estimated_average_generation_mw"] = (
    hydro[
        "estimated_average_generation_mw"
    ].fillna(0)
)


# ============================================================
# 11. TOTAL EXTERNAL HYDRO RESOURCE
# ============================================================

system_hydro_average = float(

    hydro[
        "estimated_average_generation_mw"
    ].sum()

)


# ============================================================
# 12. DELHI HYDRO ALLOCATION
# ============================================================

external_hydro_available = (

    system_hydro_average
    *
    DELHI_HYDRO_ALLOCATION

)


# Local Delhi hydro, if any, can also be included.

total_hydro_available = (

    local_hydro_capacity
    +
    external_hydro_available

)


# Never allow hydro to exceed the total demand.

total_hydro_available = min(

    total_hydro_available,

    predicted_demand

)


# ============================================================
# 13. OTHER RESOURCE CAPACITIES
# ============================================================

usable_wind = wind_capacity

usable_biomass = biomass_capacity

usable_waste = waste_capacity


# ============================================================
# 14. GRID
# ============================================================

grid_capacity = predicted_demand


# ============================================================
# 15. RESOURCE TABLE
# ============================================================

resources = [

    (
        "Solar",
        usable_solar,
        1.0
    ),

    (
        "Wind",
        usable_wind,
        1.5
    ),

    (
        "Hydro",
        total_hydro_available,
        2.0
    ),

    (
        "Biomass",
        usable_biomass,
        3.0
    ),

    (
        "Waste-to-Energy",
        usable_waste,
        3.5
    ),

    (
        "Grid",
        grid_capacity,
        5.0
    )

]


# ============================================================
# 16. PRINT INPUT INFORMATION
# ============================================================

print(
    "\n=========================================="
)

print(
    "FINAL RESOURCE OPTIMIZER V2"
)

print(
    "=========================================="
)


print(
    f"\nDate: "
    f"{selected_date.date()}"
)


print(
    f"Predicted demand: "
    f"{predicted_demand:.2f} MW"
)


# ============================================================
# WEATHER
# ============================================================

print(
    "\nWeather"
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
    f"Precipitation: "
    f"{precipitation:.2f}"
)


print(
    f"Estimated solar availability: "
    f"{solar_availability * 100:.2f}%"
)


# ============================================================
# HYDRO
# ============================================================

print(
    "\nHydro modelling"
)


print(
    f"Historical system hydro equivalent: "
    f"{system_hydro_average:.2f} MW"
)


print(
    f"Delhi hydro allocation assumption: "
    f"{DELHI_HYDRO_ALLOCATION * 100:.1f}%"
)


print(
    f"External hydro available: "
    f"{external_hydro_available:.2f} MW"
)


print(
    f"Local Delhi hydro capacity: "
    f"{local_hydro_capacity:.2f} MW"
)


# ============================================================
# AVAILABLE RESOURCES
# ============================================================

print(
    "\nAvailable resources"
)


for name, capacity, cost in resources:

    print(
        f"{name:18s}: "
        f"{capacity:.2f} MW"
    )


# ============================================================
# 17. OPTIMIZATION ARRAYS
# ============================================================

names = [

    resource[0]

    for resource in resources

]


capacities = np.array(

    [

        max(
            float(resource[1]),
            0
        )

        for resource in resources

    ],

    dtype=float

)


costs = np.array(

    [

        float(resource[2])

        for resource in resources

    ],

    dtype=float

)


# ============================================================
# 18. SUPPLY = DEMAND
# ============================================================

A_eq = [

    [1] *
    len(resources)

]


b_eq = [

    predicted_demand

]


bounds = [

    (
        0,
        capacities[i]
    )

    for i in range(
        len(resources)
    )

]


# ============================================================
# 19. RUN LINEAR PROGRAMMING
# ============================================================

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
# 20. ALLOCATIONS
# ============================================================

allocation = np.array(
    result.x,
    dtype=float
)


total_supply = (
    allocation.sum()
)


# ============================================================
# 21. DISPLAY OPTIMIZED MIX
# ============================================================

print(
    "\n=========================================="
)

print(
    "OPTIMIZED ENERGY MIX"
)

print(
    "=========================================="
)


for i, name in enumerate(names):

    amount = allocation[i]


    if predicted_demand > 0:

        percentage = (

            amount /
            predicted_demand
            *
            100

        )

    else:

        percentage = 0


    print(

        f"{name:18s}: "
        f"{amount:10.2f} MW "
        f"({percentage:6.2f}%)"

    )


# ============================================================
# 22. FINAL VALIDATION
# ============================================================

difference = abs(

    total_supply
    -
    predicted_demand

)


renewable_supply = (

    allocation[0]
    +
    allocation[1]
    +
    allocation[2]
    +
    allocation[3]
    +
    allocation[4]

)


renewable_percentage = (

    renewable_supply /
    predicted_demand *
    100

)


grid_percentage = (

    allocation[5] /
    predicted_demand *
    100

)


print(
    "\n=========================================="
)

print(
    "FINAL VALIDATION"
)

print(
    "=========================================="
)


print(

    f"Required demand : "
    f"{predicted_demand:.2f} MW"

)


print(

    f"Total supplied  : "
    f"{total_supply:.2f} MW"

)


print(

    f"Difference      : "
    f"{difference:.8f} MW"

)


print(

    f"Renewable share : "
    f"{renewable_percentage:.2f}%"

)


print(

    f"Grid share      : "
    f"{grid_percentage:.2f}%"

)


# ============================================================
# 23. VALIDATION STATUS
# ============================================================

if difference < 0.01:

    print(
        "\nOptimization successful!"
    )

else:

    print(
        "\nWARNING: Supply does not "
        "match demand."
    )


# ============================================================
# 24. SAVE RESULT
# ============================================================

output = pd.DataFrame({

    "resource":
        names,

    "available_mw":
        capacities,

    "allocated_mw":
        allocation,

    "percentage":
        (
            allocation /
            predicted_demand *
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


print(
    "=========================================="
)