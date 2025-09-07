import torch
import torch.nn as nn
import numpy as np
from sklearn.preprocessing import MinMaxScaler
from typing import Dict
from datetime import timedelta
import logging
import warnings
import time

global_start_time = time.time()

warnings.filterwarnings("ignore", category=FutureWarning)

class TimeEncoding(nn.Module):
    def __init__(self, d_model):
        super().__init__()
        self.linear = nn.Linear(1, d_model)

    def forward(self, t):
        return self.linear(t.unsqueeze(-1).float())

class IsaacLSTM(nn.Module):
    def __init__(self, input_size, hidden_size, num_layers, output_size):
        super().__init__()
        self.hidden_size = hidden_size
        self.num_layers = num_layers

        self.time_encoding = TimeEncoding(input_size)
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True, bidirectional=True)
        self.attn = nn.MultiheadAttention(embed_dim=hidden_size * 2, num_heads=4, batch_first=True)
        self.norm = nn.LayerNorm(hidden_size * 2)
        self.dropout = nn.Dropout(0.2)
        self.residual_fc = nn.Sequential(
            nn.Linear(hidden_size * 2, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, output_size)
        )

    def forward(self, x):
        time_steps = torch.arange(x.size(1), device=x.device).repeat(x.size(0), 1)
        time_embed = self.time_encoding(time_steps)
        x = x + time_embed

        h0 = torch.zeros(self.num_layers * 2, x.size(0), self.hidden_size).to(x.device)
        c0 = torch.zeros(self.num_layers * 2, x.size(0), self.hidden_size).to(x.device)
        lstm_out, _ = self.lstm(x, (h0, c0))

        attn_out, _ = self.attn(lstm_out, lstm_out, lstm_out)
        combined = self.norm(attn_out + lstm_out)
        pooled = torch.mean(combined, dim=1)
        out = self.residual_fc(self.dropout(pooled))
        return out

def prepare_features(data: np.ndarray, lookback: int):
    if data.ndim == 1:
        data = data.reshape(-1, 1)
    scaler = MinMaxScaler()
    scaled_data = scaler.fit_transform(data)
    X, y = [], []
    for i in range(lookback, len(scaled_data)):
        X.append(scaled_data[i - lookback:i])
        y.append(scaled_data[i, 0])
    return np.array(X), np.array(y), scaler

def train_lstm_model(
    data: np.ndarray,
    lookback: int,
    epochs: int,
    batch_size: int,
    early_stopping_patience: int = 5,
    device: str = 'cuda' if torch.cuda.is_available() else 'cpu'
) -> Dict:

    X, y, scaler = prepare_features(data, lookback)
    train_size = int(0.8 * len(X))
    X_train = torch.FloatTensor(X[:train_size]).to(device)
    y_train = torch.FloatTensor(y[:train_size]).unsqueeze(1).to(device)
    X_test = torch.FloatTensor(X[train_size:]).to(device)
    y_test = torch.FloatTensor(y[train_size:]).unsqueeze(1).to(device)

    model = IsaacLSTM(input_size=X.shape[2], hidden_size=128, num_layers=2, output_size=1).to(device)
    criterion = nn.MSELoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.001, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', patience=3, factor=0.5)
    scaler_amp = torch.cuda.amp.GradScaler()

    best_loss = float('inf')
    patience_counter = 0
    stop_epoch = -1

    for epoch in range(epochs):
        model.train()
        for i in range(0, len(X_train), batch_size):
            batch_X = X_train[i:i + batch_size]
            batch_y = y_train[i:i + batch_size]

            with torch.cuda.amp.autocast():
                outputs = model(batch_X)
                loss = criterion(outputs, batch_y)

            optimizer.zero_grad()
            scaler_amp.scale(loss).backward()
            scaler_amp.step(optimizer)
            scaler_amp.update()

            current_batch = i // batch_size + 1
            total_batches = len(range(0, len(X_train), batch_size))
            completed_batches = epoch * total_batches + current_batch
            total_batches_all_epochs = epochs * total_batches

            elapsed_time = time.time() - global_start_time
            estimated_total_time = (elapsed_time / completed_batches) * total_batches_all_epochs
            eta_seconds = max(estimated_total_time - elapsed_time, 0)

            eta_formatted = str(timedelta(seconds=int(eta_seconds)))

            logging.info(
                f"🧠 Epoch {epoch+1}/{epochs} | Batch {current_batch}/{total_batches} | "
                f"Loss: {loss.item():.6f} | ⏱ ETA: {eta_formatted}"
            )

        model.eval()
        with torch.no_grad():
            val_outputs = model(X_test)
            val_loss = criterion(val_outputs, y_test)

        logging.info(f"🧪 Epoch {epoch+1} | Validation Loss: {val_loss.item():.6f}")
        scheduler.step(val_loss)

        if val_loss.item() < best_loss:
            best_loss = val_loss.item()
            patience_counter = 0
        else:
            patience_counter += 1
            if patience_counter >= early_stopping_patience:
                logging.info(f"⏹️ Early stopping triggered at epoch {epoch+1}")
                stop_epoch = epoch + 1
                break

    model.eval()
    with torch.no_grad():
        full_X = torch.FloatTensor(X).to(device)
        predictions = model(full_X).cpu().numpy()

    predictions = scaler.inverse_transform(
        np.hstack([predictions, np.zeros((predictions.shape[0], data.shape[1] - 1))])
    )[:, 0]

    logging.info(f"✅ Training complete in ⏱ {time.time() - global_start_time:.2f}s")

    return {
        "predictions": predictions,
        "lookback": lookback,
        "val_loss": best_loss,
        "scaler": scaler,
        "model": model,
        "stop_epoch": stop_epoch if stop_epoch > 0 else epochs
    }
