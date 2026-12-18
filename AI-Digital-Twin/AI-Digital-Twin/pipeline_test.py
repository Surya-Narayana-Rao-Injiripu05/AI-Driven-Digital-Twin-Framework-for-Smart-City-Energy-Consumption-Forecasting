import pandas as pd
import numpy as np


# ============================================================
# LOAD WEATHER DATA
# ============================================================

df = pd.read_csv(
    "dataset/df_final.csv"
)

df["DATE"] = pd.to_datetime(
    df["DATE"],
    dayfirst=True
)

df = df.sort_values(
    "DATE"
)


# ============================================================
# BASIC DATA CHECK
# ============================================================

print("======================================")
print("PIPELINE DATA VALIDATION")
print("======================================")


print(
    f"Rows: {len(df)}"
)

print(
    f"Start: {df['DATE'].min().date()}"
)

print(
    f"End: {df['DATE'].max().date()}"
)


print("\nDemand statistics:")

print(
    df["POWER_DEMAND"].describe()
)


# ============================================================
# ZERO DEMAND
# ============================================================

zero_count = (
    df["POWER_DEMAND"] == 0
).sum()


print(
    f"\nZero-demand rows: "
    f"{zero_count}"
)


# ============================================================
# WEATHER CHECK
# ============================================================

weather_columns = [

    "temp",

    "humidity",

    "precip",

    "cloudcover",

    "solarradiation",

    "solarenergy"

]


print(
    "\nMissing weather values:"
)


print(
    df[
        weather_columns
    ]
    .isnull()
    .sum()
)


# ============================================================
# WEATHER RANGE
# ============================================================

print(
    "\nWeather ranges:"
)


for column in weather_columns:

    print(

        f"{column:18s}: "

        f"{df[column].min():.2f}"

        f" → "

        f"{df[column].max():.2f}"

    )


# ============================================================
# SEASONAL SAMPLES
# ============================================================

print(
    "\nSample summer dates:"
)


summer = df[
    df["DATE"].dt.month.isin(
        [4, 5, 6]
    )
]


print(
    summer[
        [
            "DATE",
            "POWER_DEMAND",
            "temp",
            "solarradiation",
            "solarenergy",
            "cloudcover"
        ]
    ]
    .head(5)
    .to_string(
        index=False
    )
)


print(
    "\nSample rainy-season dates:"
)


rainy = df[
    df["DATE"].dt.month.isin(
        [7, 8, 9]
    )
]


print(
    rainy[
        [
            "DATE",
            "POWER_DEMAND",
            "temp",
            "precip",
            "solarradiation",
            "cloudcover"
        ]
    ]
    .head(5)
    .to_string(
        index=False
    )
)


print(
    "\n======================================"
)

print(
    "DATA VALIDATION COMPLETE"
)

print(
    "======================================"
)