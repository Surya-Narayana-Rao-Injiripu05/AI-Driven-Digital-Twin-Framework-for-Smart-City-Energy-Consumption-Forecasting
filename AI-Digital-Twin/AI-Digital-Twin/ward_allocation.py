import pandas as pd
import numpy as np

from predict import get_predicted_demand


# ============================================================
# FILE
# ============================================================

POPULATION_FILE = (
    "dataset/SEC_WW_POP_2022.csv"
)


# ============================================================
# 1. LOAD WARD DATA
# ============================================================

df = pd.read_csv(
    POPULATION_FILE
)


print("==============================")
print("DELHI WARD ALLOCATION")
print("==============================")


print("\nColumns:")
print(
    df.columns.tolist()
)


# ============================================================
# 2. FIND POPULATION COLUMN
# ============================================================

population_column = None


possible_columns = [
    "total_population",
    "Total Population",
    "population",
    "Population"
]


for column in possible_columns:

    if column in df.columns:

        population_column = column

        break


if population_column is None:

    raise ValueError(
        "Population column was not found."
    )


# ============================================================
# 3. CLEAN POPULATION
# ============================================================

df[population_column] = pd.to_numeric(
    df[population_column],
    errors="coerce"
)


df = df[
    df[population_column] > 0
].copy()


# ============================================================
# 4. GET LSTM DEMAND
# ============================================================

total_demand = float(
    get_predicted_demand()
)


# ============================================================
# 5. POPULATION WEIGHTS
# ============================================================

total_population = (
    df[population_column].sum()
)


df["population_share"] = (
    df[population_column]
    /
    total_population
)


# ============================================================
# 6. ESTIMATED WARD DEMAND
# ============================================================

df["estimated_demand"] = (
    total_demand *
    df["population_share"]
)


# ============================================================
# 7. DISPLAY
# ============================================================

print(
    f"\nTotal predicted demand: "
    f"{total_demand:.2f}"
)


print(
    f"Total population: "
    f"{total_population:,.0f}"
)


print(
    f"Wards: "
    f"{len(df)}"
)


print("\nTop 10 estimated demand wards:")


print(
    df[
        [
            "wardno",
            "ward",
            population_column,
            "estimated_demand"
        ]
    ]
    .sort_values(
        "estimated_demand",
        ascending=False
    )
    .head(10)
    .to_string(index=False)
)


# ============================================================
# 8. CHECK
# ============================================================

estimated_total = (
    df["estimated_demand"].sum()
)


print("\nVerification:")


print(
    f"Allocated demand: "
    f"{estimated_total:.2f}"
)


print(
    f"LSTM demand: "
    f"{total_demand:.2f}"
)


print(
    f"Difference: "
    f"{abs(estimated_total - total_demand):.6f}"
)


# ============================================================
# 9. SAVE
# ============================================================

df.to_csv(
    "dataset/ward_demand_estimation.csv",
    index=False
)


print(
    "\nSaved:"
)

print(
    "dataset/ward_demand_estimation.csv"
)