import pandas as pd
import numpy as np
import tensorflow as tf
import joblib


# ============================================================
# FILES
# ============================================================
import os

# ============================================================
# FILE PATHS
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

DATA_FILE = os.path.join(
    BASE_DIR,
    "dataset",
    "df_final.csv"
)

MODEL_FILE = os.path.join(
    BASE_DIR,
    "models",
    "lstm_demand.keras"
)

X_SCALER_FILE = os.path.join(
    BASE_DIR,
    "models",
    "lstm_X_scaler.pkl"
)

Y_SCALER_FILE = os.path.join(
    BASE_DIR,
    "models",
    "lstm_y_scaler.pkl"
)

print("BASE DIR:", BASE_DIR)
print("MODEL:", MODEL_FILE)
print("MODEL EXISTS:", os.path.isfile(MODEL_FILE))
print("X SCALER EXISTS:", os.path.isfile(X_SCALER_FILE))
print("Y SCALER EXISTS:", os.path.isfile(Y_SCALER_FILE))
print("DATA EXISTS:", os.path.isfile(DATA_FILE))


# ============================================================
# FEATURES
# ============================================================

weather_features = [
    "tempmax",
    "tempmin",
    "temp",
    "feelslikemax",
    "feelslikemin",
    "feelslike",
    "dew",
    "humidity",
    "precip",
    "precipprob",
    "precipcover",
    "windgust",
    "windspeed",
    "winddir",
    "sealevelpressure",
    "cloudcover",
    "visibility",
    "solarradiation",
    "solarenergy",
    "uvindex",
    "severerisk",
    "moonphase"
]

TARGET = "POWER_DEMAND"

FEATURES = weather_features + [TARGET]

SEQUENCE_LENGTH = 7


# ============================================================
# LOAD MODEL / DATA ONCE
# ============================================================

model = tf.keras.models.load_model(
    MODEL_FILE
)

X_scaler = joblib.load(
    X_SCALER_FILE
)

y_scaler = joblib.load(
    Y_SCALER_FILE
)

df = pd.read_csv(
    DATA_FILE
)

df["DATE"] = pd.to_datetime(
    df["DATE"],
    dayfirst=True
)

df = df.sort_values(
    "DATE"
).reset_index(drop=True)

# Same treatment used during LSTM training
df = df[
    df[TARGET] > 0
].reset_index(drop=True)


# ============================================================
# PREDICTION FUNCTION
# ============================================================

def predict_for_date(target_date):

    target_date = pd.Timestamp(
        target_date
    )

    matches = df.index[
        df["DATE"] == target_date
    ]

    if len(matches) == 0:

        raise ValueError(
            f"Date {target_date.date()} "
            "not found in dataset."
        )

    target_index = matches[0]

    if target_index < SEQUENCE_LENGTH:

        raise ValueError(
            "Not enough previous days "
            "to create a 7-day sequence."
        )

    # Previous 7 days only
    history = df.loc[
        target_index - SEQUENCE_LENGTH:
        target_index - 1,
        FEATURES
    ]

    X = history.values

    X_scaled = X_scaler.transform(
        X
    )

    X_input = np.expand_dims(
        X_scaled,
        axis=0
    )

    prediction_scaled = model.predict(
        X_input,
        verbose=0
    )

    prediction = y_scaler.inverse_transform(
        prediction_scaled
    )

    predicted_demand = float(
        prediction[0][0]
    )

    actual_demand = float(
        df.loc[target_index, TARGET]
    )

    weather = df.loc[
        target_index
    ]

    return {
        "date": target_date.strftime(
            "%Y-%m-%d"
        ),
        "predicted_demand":
            predicted_demand,
        "actual_demand":
            actual_demand,
        "weather": weather
    }


# ============================================================
# LATEST-DAY HELPER
# ============================================================

def get_predicted_demand():

    latest_date = df["DATE"].max()

    result = predict_for_date(
        latest_date
    )

    return result[
        "predicted_demand"
    ]
def get_latest_prediction():
    """
    Returns the latest actual and LSTM predicted demand.
    """
    latest_date = df["DATE"].max()

    result = predict_for_date(latest_date)

    return {
        "date": result["date"],
        "actual_demand": float(result["actual_demand"]),
        "predicted_demand": float(result["predicted_demand"])
    }
# ============================================================
# TEST WHEN RUN DIRECTLY
# ============================================================

if __name__ == "__main__":

    latest_date = df["DATE"].max()

    result = predict_for_date(
        latest_date
    )

    print(
        "\n=============================="
    )

    print(
        "LSTM DEMAND PREDICTION"
    )

    print(
        "=============================="
    )

    print(
        f"Date: {result['date']}"
    )

    print(
        f"Actual demand: "
        f"{result['actual_demand']:.2f}"
    )

    print(
        f"Predicted demand: "
        f"{result['predicted_demand']:.2f}"
    )

    print(
        "=============================="
    )