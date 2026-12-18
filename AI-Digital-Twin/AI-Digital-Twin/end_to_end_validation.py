import numpy as np
import pandas as pd
from scipy.optimize import linprog

from predict import predict_for_date


# ============================================================
# FILES
# ============================================================

RENEWABLE_FILE = (
    "dataset/renewable_energy_dataset.csv"
)

HYDRO_FILE = (
    "dataset/hydro_dataset_cleaned.csv"
)

WEATHER_FILE = (
    "dataset/df_final.csv"
)


# ============================================================
# HYDRO SCENARIO ASSUMPTION
# ============================================================

# The hydro dataset contains historical state/region-level
# generation, not real-time Delhi power-flow data.
#
# Therefore we explicitly assume that 20% of the estimated
# external hydro resource can be allocated toward Delhi.

DELHI_HYDRO_ALLOCATION = 0.20


# ============================================================
# RESOURCE PLANNING COSTS
# ============================================================

# Lower value = preferred source.
#
# These are planning weights, NOT electricity prices.

RESOURCE_COSTS = {

    "Solar": 1.0,

    "Wind": 1.5,

    "Hydro": 2.0,

    "Biomass": 3.0,

    "Waste-to-Energy": 3.5,

    "Grid": 5.0

}


# ============================================================
# 1. LOAD DATA
# ============================================================

print(
    "\nLoading resource datasets..."
)


renewable = pd.read_csv(
    RENEWABLE_FILE
)


hydro = pd.read_csv(
    HYDRO_FILE
)


weather = pd.read_csv(
    WEATHER_FILE
)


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
# 2. DELHI RENEWABLE CAPACITY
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


def safe_capacity(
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


solar_capacity = safe_capacity(
    latest_delhi,
    "Installed - Solar Power"
)


wind_capacity = safe_capacity(
    latest_delhi,
    "Installed - Wind Power"
)


biomass_capacity = safe_capacity(
    latest_delhi,
    "Installed - Bio-Mass Power"
)


waste_capacity = safe_capacity(
    latest_delhi,
    "Installed - Waste to Energy"
)


local_hydro_capacity = safe_capacity(
    latest_delhi,
    "Installed - Small Hydro Power"
)


# ============================================================
# 3. PREPARE HYDRO DATA
# ============================================================

hydro_capacity_column = (
    "monitored_capacity_mw"
)


hydro[
    hydro_capacity_column
] = pd.to_numeric(
    hydro[
        hydro_capacity_column
    ],
    errors="coerce"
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
# 4. HYDRO HISTORICAL CAPACITY FACTOR
# ============================================================

capacity_factor_columns = []


for column in hydro_year_columns:

    generation_mwh = (
        hydro[column] *
        1000.0
    )


    theoretical_mwh = (
        hydro[
            hydro_capacity_column
        ]
        *
        8760.0
    )


    factor_column = (
        column +
        "_capacity_factor"
    )


    hydro[
        factor_column
    ] = np.where(

        theoretical_mwh > 0,

        generation_mwh /
        theoretical_mwh,

        np.nan

    )


    capacity_factor_columns.append(
        factor_column
    )


# ============================================================
# 5. MEDIAN HISTORICAL CAPACITY FACTOR
# ============================================================

hydro[
    "historical_median_capacity_factor"
] = hydro[
    capacity_factor_columns
].median(
    axis=1
)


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
# 6. ESTIMATED SYSTEM HYDRO GENERATION
# ============================================================

hydro[
    "estimated_average_generation_mw"
] = (

    hydro[
        hydro_capacity_column
    ]

    *

    hydro[
        "historical_median_capacity_factor"
    ]

)


hydro[
    "estimated_average_generation_mw"
] = hydro[
    "estimated_average_generation_mw"
].fillna(0)


system_hydro_average = float(

    hydro[
        "estimated_average_generation_mw"
    ].sum()

)


# ============================================================
# 7. DELHI HYDRO AVAILABILITY
# ============================================================

external_hydro_available = (

    system_hydro_average
    *
    DELHI_HYDRO_ALLOCATION

)


external_hydro_available = max(

    external_hydro_available,

    0

)


# ============================================================
# 8. SOLAR AVAILABILITY FUNCTION
# ============================================================

solar_energy_reference = (
    weather[
        "solarenergy"
    ]
    .quantile(0.95)
)


solar_radiation_reference = (
    weather[
        "solarradiation"
    ]
    .quantile(0.95)
)


def calculate_solar_availability(
    weather_row
):

    solar_energy = float(
        weather_row["solarenergy"]
    )


    solar_radiation = float(
        weather_row["solarradiation"]
    )


    cloud_cover = float(
        weather_row["cloudcover"]
    )


    if (
        solar_energy_reference > 0
    ):

        energy_factor = (
            solar_energy /
            solar_energy_reference
        )

    else:

        energy_factor = 0.0


    if (
        solar_radiation_reference > 0
    ):

        radiation_factor = (
            solar_radiation /
            solar_radiation_reference
        )

    else:

        radiation_factor = 0.0


    cloud_factor = (
        1 -
        cloud_cover /
        100.0
    )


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


    availability = (

        0.50 * energy_factor

        +

        0.30 * radiation_factor

        +

        0.20 * cloud_factor

    )


    return float(
        np.clip(
            availability,
            0,
            1
        )
    )


# ============================================================
# 9. DATES TO TEST
# ============================================================

test_dates = [

    "2022-05-15",

    "2022-07-15",

    "2022-09-15",

    "2023-01-15",

    "2023-05-15",

    "2023-07-15",

    "2023-09-15",

    "2024-01-15",

    "2024-05-15",

    "2024-09-18"

]


# ============================================================
# 10. RESULTS
# ============================================================

results = []


print(
    "\n=========================================="
)

print(
    "FINAL END-TO-END PIPELINE VALIDATION"
)

print(
    "=========================================="
)


# ============================================================
# 11. TEST EVERY DATE
# ============================================================

for date in test_dates:

    print(
        f"\nTesting {date}..."
    )


    try:

        # ----------------------------------------------------
        # A. LSTM PREDICTION
        # ----------------------------------------------------

        prediction = predict_for_date(
            date
        )


        predicted_demand = float(
            prediction[
                "predicted_demand"
            ]
        )


        actual_demand = float(
            prediction[
                "actual_demand"
            ]
        )


        weather_row = prediction[
            "weather"
        ]


        # ----------------------------------------------------
        # B. FORECAST ERROR
        # ----------------------------------------------------

        forecast_error = abs(

            actual_demand
            -
            predicted_demand

        )


        if actual_demand != 0:

            forecast_error_percent = (

                forecast_error
                /
                abs(actual_demand)
                *
                100

            )

        else:

            forecast_error_percent = np.nan


        # ----------------------------------------------------
        # C. SOLAR
        # ----------------------------------------------------

        solar_factor = (
            calculate_solar_availability(
                weather_row
            )
        )


        solar_available = (

            solar_capacity
            *
            solar_factor

        )


        # ----------------------------------------------------
        # D. HYDRO
        # ----------------------------------------------------

        hydro_available = min(

            (
                local_hydro_capacity
                +
                external_hydro_available
            ),

            predicted_demand

        )


        # ----------------------------------------------------
        # E. OTHER RESOURCES
        # ----------------------------------------------------

        wind_available = min(

            wind_capacity,

            predicted_demand

        )


        biomass_available = min(

            biomass_capacity,

            predicted_demand

        )


        waste_available = min(

            waste_capacity,

            predicted_demand

        )


        grid_available = (
            predicted_demand
        )


        # ----------------------------------------------------
        # F. RESOURCE LIST
        # ----------------------------------------------------

        resource_names = [

            "Solar",

            "Wind",

            "Hydro",

            "Biomass",

            "Waste-to-Energy",

            "Grid"

        ]


        resource_capacities = [

            solar_available,

            wind_available,

            hydro_available,

            biomass_available,

            waste_available,

            grid_available

        ]


        resource_costs = [

            RESOURCE_COSTS["Solar"],

            RESOURCE_COSTS["Wind"],

            RESOURCE_COSTS["Hydro"],

            RESOURCE_COSTS["Biomass"],

            RESOURCE_COSTS[
                "Waste-to-Energy"
            ],

            RESOURCE_COSTS["Grid"]

        ]


        # ----------------------------------------------------
        # G. OPTIMIZATION
        # ----------------------------------------------------

        A_eq = [

            [1] *
            len(resource_names)

        ]


        b_eq = [

            predicted_demand

        ]


        bounds = [

            (
                0,
                max(
                    float(capacity),
                    0
                )

            )

            for capacity
            in resource_capacities

        ]


        optimization = linprog(

            c=np.array(
                resource_costs,
                dtype=float
            ),

            A_eq=A_eq,

            b_eq=b_eq,

            bounds=bounds,

            method="highs"

        )


        if not optimization.success:

            raise RuntimeError(
                optimization.message
            )


        allocations = np.array(
            optimization.x,
            dtype=float
        )


        total_supply = (
            allocations.sum()
        )


        supply_error = abs(

            total_supply
            -
            predicted_demand

        )


        # ----------------------------------------------------
        # H. RENEWABLE CONTRIBUTION
        # ----------------------------------------------------

        renewable_supply = (

            allocations[0]
            +
            allocations[1]
            +
            allocations[2]
            +
            allocations[3]
            +
            allocations[4]

        )


        renewable_percentage = (

            renewable_supply
            /
            predicted_demand
            *
            100

        )


        grid_percentage = (

            allocations[5]
            /
            predicted_demand
            *
            100

        )


        # ----------------------------------------------------
        # I. SAVE RESULTS
        # ----------------------------------------------------

        results.append({

            "date":
                date,

            "actual_demand":
                actual_demand,

            "predicted_demand":
                predicted_demand,

            "forecast_error":
                forecast_error,

            "forecast_error_percent":
                forecast_error_percent,

            "solar_availability_percent":
                solar_factor * 100,

            "solar_mw":
                allocations[0],

            "wind_mw":
                allocations[1],

            "hydro_mw":
                allocations[2],

            "biomass_mw":
                allocations[3],

            "waste_mw":
                allocations[4],

            "grid_mw":
                allocations[5],

            "renewable_percentage":
                renewable_percentage,

            "grid_percentage":
                grid_percentage,

            "total_supply":
                total_supply,

            "supply_error":
                supply_error

        })


        # ----------------------------------------------------
        # J. DISPLAY DATE RESULT
        # ----------------------------------------------------

        print(
            f"Actual demand       : "
            f"{actual_demand:.2f} MW"
        )


        print(
            f"Predicted demand    : "
            f"{predicted_demand:.2f} MW"
        )


        print(
            f"Forecast error      : "
            f"{forecast_error:.2f} MW"
        )


        print(
            f"Solar availability  : "
            f"{solar_factor * 100:.2f}%"
        )


        print(
            f"Solar contribution  : "
            f"{allocations[0]:.2f} MW"
        )


        print(
            f"Hydro contribution  : "
            f"{allocations[2]:.2f} MW"
        )


        print(
            f"Grid contribution   : "
            f"{allocations[5]:.2f} MW"
        )


        print(
            f"Renewable share     : "
            f"{renewable_percentage:.2f}%"
        )


        print(
            f"Supply validation    : "
            f"{supply_error:.8f} MW"
        )


    except Exception as error:

        print(
            f"FAILED: {error}"
        )


# ============================================================
# 12. CONVERT TO DATAFRAME
# ============================================================

results_df = pd.DataFrame(
    results
)


if results_df.empty:

    raise RuntimeError(
        "No test dates completed successfully."
    )


# ============================================================
# 13. FINAL STATISTICS
# ============================================================

mean_absolute_error = (

    results_df[
        "forecast_error"
    ]
    .mean()

)


mean_percentage_error = (

    results_df[
        "forecast_error_percent"
    ]
    .mean()

)


max_supply_error = (

    results_df[
        "supply_error"
    ]
    .max()

)


valid_resource_allocations = (

    results_df[
        "supply_error"
    ]
    <
    0.01

).sum()


total_tested = len(
    results_df
)


average_renewable_share = (

    results_df[
        "renewable_percentage"
    ]
    .mean()

)


average_grid_share = (

    results_df[
        "grid_percentage"
    ]
    .mean()

)


# ============================================================
# 14. DISPLAY FINAL SUMMARY
# ============================================================

print(
    "\n=========================================="
)

print(
    "FINAL VALIDATION SUMMARY"
)

print(
    "=========================================="
)


print(
    f"\nDates tested: "
    f"{total_tested}"
)


print(
    f"Mean forecast error: "
    f"{mean_absolute_error:.2f} MW"
)


print(
    f"Mean forecast error %: "
    f"{mean_percentage_error:.2f}%"
)


print(
    f"Average renewable share: "
    f"{average_renewable_share:.2f}%"
)


print(
    f"Average grid share: "
    f"{average_grid_share:.2f}%"
)


print(
    f"Maximum supply error: "
    f"{max_supply_error:.8f} MW"
)


print(
    f"Valid resource allocations: "
    f"{valid_resource_allocations}/"
    f"{total_tested}"
)


# ============================================================
# 15. PIPELINE STATUS
# ============================================================

print(
    "\n=========================================="
)


if (

    valid_resource_allocations
    ==
    total_tested

):

    print(
        "FORECAST → RESOURCE PIPELINE: PASS"
    )

else:

    print(
        "FORECAST → RESOURCE PIPELINE: CHECK"
    )


print(
    "=========================================="
)


# ============================================================
# 16. SAVE
# ============================================================

results_df.to_csv(

    "dataset/final_end_to_end_results.csv",

    index=False

)


print(
    "\nSaved:"
)

print(
    "dataset/final_end_to_end_results.csv"
)