import pandas as pd
import numpy as np
import tensorflow as tf

from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error

from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Input, LSTM, Dense, Dropout

import matplotlib.pyplot as plt


# ==========================================
# 1. LOAD DATA
# ==========================================

df = pd.read_csv("dataset/df_final.csv")

df["DATE"] = pd.to_datetime(df["DATE"], dayfirst=True)

df = df.sort_values("DATE").reset_index(drop=True)


# ==========================================
# 2. SELECT FEATURES
# ==========================================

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


# ==========================================
# 3. REMOVE SUSPICIOUS ZERO VALUES
# ==========================================

df = df[df[target] > 0].reset_index(drop=True)


# ==========================================
# 4. CREATE INPUT FEATURES
# ==========================================

# V2 = Weather + Previous Electricity Demand

features = weather_features + [target]

X = df[features].values
y = df[[target]].values


print("Number of input features:", len(features))


# ==========================================
# 5. SCALE DATA
# ==========================================

X_scaler = MinMaxScaler()
y_scaler = MinMaxScaler()

X_scaled = X_scaler.fit_transform(X)
y_scaled = y_scaler.fit_transform(y)


# ==========================================
# 6. CREATE 7-DAY SEQUENCES
# ==========================================

sequence_length = 7

X_sequences = []
y_sequences = []

for i in range(sequence_length, len(df)):

    X_sequences.append(
        X_scaled[i-sequence_length:i]
    )

    y_sequences.append(
        y_scaled[i]
    )

X_sequences = np.array(X_sequences)
y_sequences = np.array(y_sequences)


print("Sequence shape:", X_sequences.shape)
print("Target shape:", y_sequences.shape)


# ==========================================
# 7. TRAIN / TEST SPLIT
# ==========================================

split = int(len(X_sequences) * 0.8)

X_train = X_sequences[:split]
X_test = X_sequences[split:]

y_train = y_sequences[:split]
y_test = y_sequences[split:]


print("Training samples:", len(X_train))
print("Testing samples:", len(X_test))


# ==========================================
# 8. BUILD LSTM V2
# ==========================================

model = Sequential([
    Input(shape=(X_train.shape[1], X_train.shape[2])),

    LSTM(64),

    Dropout(0.2),

    Dense(32, activation="relu"),

    Dense(1)
])


model.compile(
    optimizer="adam",
    loss="mse"
)


model.summary()


# ==========================================
# 9. TRAIN
# ==========================================

history = model.fit(
    X_train,
    y_train,
    epochs=30,
    batch_size=16,
    validation_split=0.1,
    verbose=1
)


# ==========================================
# 10. PREDICT
# ==========================================

predictions_scaled = model.predict(X_test)

predictions = y_scaler.inverse_transform(
    predictions_scaled
)

actual = y_scaler.inverse_transform(
    y_test
)

# ==========================================
# ACCURACY PERCENTAGE
# ==========================================

actual_flat = actual.flatten()
predictions_flat = predictions.flatten()

# Avoid division by zero
non_zero = actual_flat != 0

accuracy_values = (
    1 -
    np.abs(
        actual_flat[non_zero]
        -
        predictions_flat[non_zero]
    )
    /
    actual_flat[non_zero]
) * 100

accuracy = np.mean(
    accuracy_values
)

# Keep accuracy between 0 and 100
accuracy = np.clip(
    accuracy,
    0,
    100
)


# ==========================================
# 11. EVALUATE
# ==========================================

mae = mean_absolute_error(
    actual,
    predictions
)

rmse = np.sqrt(
    mean_squared_error(
        actual,
        predictions
    )
)


print("\n==============================")
print("LSTM V2 MODEL PERFORMANCE")
print("==============================")

print(
    f"Accuracy : {accuracy:.2f}%"
)

print(
    f"MAE      : {mae:.2f}"
)

print(
    f"RMSE     : {rmse:.2f}"
)

print("==============================")




import os
import joblib
os.makedirs("models", exist_ok=True)
os.makedirs("plots", exist_ok=True)

# Save trained LSTM
model.save("models/lstm_demand.keras")

# Save INPUT scaler
joblib.dump(
    X_scaler,
    "models/lstm_X_scaler.pkl"
)

# Save OUTPUT scaler
joblib.dump(
    y_scaler,
    "models/lstm_y_scaler.pkl"
)

print("\nLSTM model saved:")
print("models/lstm_demand.keras")

print("Input scaler saved:")
print("models/lstm_X_scaler.pkl")

print("Output scaler saved:")
print("models/lstm_y_scaler.pkl")

# ==========================================
# 12. PLOT
# ==========================================

plt.figure(figsize=(12, 6))

plt.plot(actual, label="Actual")
plt.plot(predictions, label="Predicted")

plt.title("LSTM V2 - Electricity Demand Prediction")

plt.xlabel("Test Days")
plt.ylabel("Power Demand")

plt.legend()

plt.tight_layout()

plt.savefig("plots/lstm_v2_prediction.png")

plt.show()


