import os
import joblib
import numpy as np
import pandas as pd
import tensorflow as tf
import xgboost as xgb

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)


# ============================================================
# 1. LOAD DATA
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
).reset_index(drop=True)


# ============================================================
# 2. FEATURES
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

target = "POWER_DEMAND"

features = (
    weather_features
    + [target]
)


# ============================================================
# 3. REMOVE ZERO DEMAND ROWS
# ============================================================

df = df[
    df[target] > 0
].reset_index(drop=True)


# ============================================================
# 4. CREATE THE SAME 7-DAY SEQUENCES
# ============================================================

sequence_length = 7

X_raw = df[features].values
y_raw = df[[target]].values


# ------------------------------------------------------------
# LSTM scaled data
# ------------------------------------------------------------

X_scaler = joblib.load(
    "models/lstm_X_scaler.pkl"
)

y_scaler = joblib.load(
    "models/lstm_y_scaler.pkl"
)


X_scaled = X_scaler.transform(
    X_raw
)

y_scaled = y_scaler.transform(
    y_raw
)


X_sequences = []
y_sequences = []


for i in range(
    sequence_length,
    len(df)
):

    X_sequences.append(
        X_scaled[
            i-sequence_length:i
        ]
    )

    y_sequences.append(
        y_scaled[i]
    )


X_sequences = np.array(
    X_sequences
)

y_sequences = np.array(
    y_sequences
)


# ============================================================
# 5. TRAIN / TEST SPLIT
# ============================================================

split = int(
    len(X_sequences) * 0.8
)


X_train_lstm = X_sequences[:split]
X_test_lstm = X_sequences[split:]

y_train_lstm = y_sequences[:split]
y_test_lstm = y_sequences[split:]


print("==============================")
print("FAIR MODEL COMPARISON")
print("==============================")

print(
    f"Total sequences : {len(X_sequences)}"
)

print(
    f"Training samples: {len(X_train_lstm)}"
)

print(
    f"Testing samples : {len(X_test_lstm)}"
)


# ============================================================
# 6. LSTM V2
# ============================================================

print("\nLoading LSTM V2...")

lstm_model = tf.keras.models.load_model(
    "models/lstm_demand.keras"
)


# ------------------------------------------------------------
# LSTM prediction
# ------------------------------------------------------------

lstm_predictions_scaled = (
    lstm_model.predict(
        X_test_lstm,
        verbose=0
    )
)


lstm_predictions = (
    y_scaler.inverse_transform(
        lstm_predictions_scaled
    )
    .flatten()
)


actual = (
    y_scaler.inverse_transform(
        y_test_lstm
    )
    .flatten()
)


# ============================================================
# 7. XGBOOST
# ============================================================

print("Preparing XGBoost data...")


X_xgb = []
y_xgb = []


for i in range(
    sequence_length,
    len(df)
):

    sequence = df[
        features
    ].iloc[
        i-sequence_length:i
    ].values

    X_xgb.append(
        sequence.flatten()
    )

    y_xgb.append(
        df[target].iloc[i]
    )


X_xgb = np.array(
    X_xgb
)

y_xgb = np.array(
    y_xgb
)


X_train_xgb = X_xgb[:split]
X_test_xgb = X_xgb[split:]

y_train_xgb = y_xgb[:split]
y_test_xgb = y_xgb[split:]


print(
    f"XGBoost input shape: "
    f"{X_xgb.shape}"
)


# ============================================================
# 8. TRAIN XGBOOST
# ============================================================

print("\nTraining XGBoost...")


xgb_model = xgb.XGBRegressor(

    n_estimators=300,

    max_depth=5,

    learning_rate=0.05,

    subsample=0.8,

    colsample_bytree=0.8,

    objective="reg:squarederror",

    random_state=42

)


xgb_model.fit(
    X_train_xgb,
    y_train_xgb
)


# ============================================================
# 9. XGBOOST PREDICTION
# ============================================================

xgb_predictions = (
    xgb_model.predict(
        X_test_xgb
    )
)


# ============================================================
# 10. METRIC FUNCTION
# ============================================================

def calculate_metrics(
    actual_values,
    predicted_values
):

    mae = mean_absolute_error(
        actual_values,
        predicted_values
    )


    rmse = np.sqrt(
        mean_squared_error(
            actual_values,
            predicted_values
        )
    )


    r2 = r2_score(
        actual_values,
        predicted_values
    )


    # MAPE
    non_zero = (
        actual_values != 0
    )


    mape = np.mean(

        np.abs(

            (
                actual_values[
                    non_zero
                ]

                -

                predicted_values[
                    non_zero
                ]
            )

            /

            actual_values[
                non_zero
            ]

        )

    ) * 100


    # Simple percentage accuracy
    accuracy_values = (

        1

        -

        np.abs(

            actual_values[
                non_zero
            ]

            -

            predicted_values[
                non_zero
            ]

        )

        /

        actual_values[
            non_zero
        ]

    ) * 100


    accuracy = np.mean(
        accuracy_values
    )


    accuracy = np.clip(
        accuracy,
        0,
        100
    )


    return {
        "MAE": mae,
        "RMSE": rmse,
        "R2": r2,
        "MAPE": mape,
        "Accuracy": accuracy
    }


# ============================================================
# 11. CALCULATE BOTH MODEL RESULTS
# ============================================================

lstm_results = calculate_metrics(
    actual,
    lstm_predictions
)


xgb_results = calculate_metrics(
    actual,
    xgb_predictions
)


# ============================================================
# 12. DISPLAY RESULTS
# ============================================================

print("\n==============================")
print("MODEL COMPARISON")
print("==============================")


print("\nLSTM V2")
print("------------------------------")

print(
    f"MAE      : "
    f"{lstm_results['MAE']:.2f}"
)

print(
    f"RMSE     : "
    f"{lstm_results['RMSE']:.2f}"
)

print(
    f"R²       : "
    f"{lstm_results['R2']:.4f}"
)

print(
    f"MAPE     : "
    f"{lstm_results['MAPE']:.2f}%"
)

print(
    f"Accuracy : "
    f"{lstm_results['Accuracy']:.2f}%"
)


print("\nXGBOOST")
print("------------------------------")

print(
    f"MAE      : "
    f"{xgb_results['MAE']:.2f}"
)

print(
    f"RMSE     : "
    f"{xgb_results['RMSE']:.2f}"
)

print(
    f"R²       : "
    f"{xgb_results['R2']:.4f}"
)

print(
    f"MAPE     : "
    f"{xgb_results['MAPE']:.2f}%"
)

print(
    f"Accuracy : "
    f"{xgb_results['Accuracy']:.2f}%"
)


# ============================================================
# 13. DETERMINE BEST MODEL
# ============================================================

# Primary criterion:
# lowest RMSE

if (
    lstm_results["RMSE"]
    <
    xgb_results["RMSE"]
):

    best_model = "LSTM V2"

else:

    best_model = "XGBoost"


print("\n==============================")
print("BEST MODEL")
print("==============================")

print(
    f"Selected model: {best_model}"
)


# ============================================================
# 14. SAVE XGBOOST MODEL
# ============================================================

os.makedirs(
    "models",
    exist_ok=True
)

xgb_model.save_model(
    "models/xgboost_model.json"
)


print(
    "\nXGBoost model saved:"
)

print(
    "models/xgboost_model.json"
)

print("==============================")