import pandas as pd
import numpy as np
from collections import deque
from datetime import timedelta
from typing import List, Dict, Any
import joblib
import os
from xgboost import XGBRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error
from statsmodels.tsa.holtwinters import ExponentialSmoothing



class PricePredictor:
    def __init__(self, model_storage_path: str = "./models"):
        self.model_storage_path = model_storage_path
        self.price_model = None
        self.trend_model = None
        self.is_trained = False

        os.makedirs(model_storage_path, exist_ok=True)

    MODEL_TYPE = "XGBoost + ExponentialSmoothing"

    @staticmethod
    def _rate_series(records, dates, default):
        # Актуальное значение на дату наблюдения, без заполнения из будущего.
        values = {pd.Timestamp(r["date"]): float(r["rate"]) for r in records or []}
        series = pd.Series(values, dtype=float).sort_index()
        if series.empty:
            return np.full(len(dates), default)
        return series.reindex(dates, method="ffill").fillna(default).to_numpy()

    @staticmethod
    def _features(date, history, rate, oil):
        """history содержит только наблюдения до прогнозируемой даты."""
        prices = np.asarray(history, dtype=float)
        changes = np.diff(prices[-8:]) / prices[-8:-1]
        return {
            "year": date.year, "month": date.month, "day": date.day,
            "day_of_year": date.timetuple().tm_yday, "day_of_week": date.weekday(),
            "month_sin": np.sin(2 * np.pi * date.month / 12),
            "month_cos": np.cos(2 * np.pi * date.month / 12),
            **{f"price_lag_{n}": prices[-min(n, len(prices))] for n in (1, 7, 30, 90)},
            **{f"price_ma_{n}": prices[-n:].mean() for n in (7, 14, 30)},
            "price_change": changes[-1] if changes.size else 0.0,
            "price_volatility": changes.std() if changes.size else 0.0,
            "usd_rub_rate": rate, "oil_price_usd": oil,
        }

    def _prepare_data(self, seed_data, exchange_rates=None, oil_prices=None):
        if not seed_data:
            raise ValueError("Нет данных для прогноза")
        df = pd.DataFrame(seed_data)
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date", kind="stable").drop_duplicates("date", keep="last").reset_index(drop=True)
        if not np.isfinite(df.price).all() or (df.price <= 0).any():
            raise ValueError("Цена должна быть положительной")
        df["rate"] = self._rate_series(exchange_rates, df.date, 90.0)
        df["oil"] = self._rate_series(oil_prices, df.date, 75.0)
        return df

    def _training_features(self, df):
        prices = df.price.to_numpy()
        return pd.DataFrame([
            self._features(df.date.iat[i], prices[max(0, i - 90):i], df.rate.iat[i-1], df.oil.iat[i-1])
            for i in range(1, len(df))
        ])

    def train(
        self,
        seed_data: List[Dict[str, Any]],
        news_data: List[Dict[str, Any]],  # noqa: ARG002
        exchange_rates: List[Dict[str, Any]] | None = None,
        oil_prices: List[Dict[str, Any]] | None = None,
    ) -> Dict[str, Any]:
        df = self._prepare_data(seed_data, exchange_rates, oil_prices)

        if len(df) < 10:
            raise ValueError("Недостаточно данных для обучения (минимум 10 точек)")

        X = self._training_features(df)
        feature_columns = list(X.columns)
        y = df.price.iloc[1:].reset_index(drop=True)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, shuffle=False
        )

        self.price_model = XGBRegressor(
            n_estimators=300, max_depth=6, learning_rate=0.05,
            subsample=0.8, colsample_bytree=0.8,
            random_state=42, n_jobs=2, verbosity=0,
        )
        self.price_model.fit(X_train, y_train)

        y_pred = self.price_model.predict(X_test)
        mae  = mean_absolute_error(y_test, y_pred)
        rmse = float(np.sqrt(mean_squared_error(y_test, y_pred)))

        # После проверки используем и последние наблюдения для рабочего прогноза.
        self.price_model.fit(X, y)

        # Holt-Winters — годовая сезонность если данных достаточно
        series = df.set_index('date')['price'].asfreq('D').ffill()
        sp = 365
        try:
            if len(series) >= sp * 2 and sp > 1:
                self.trend_model = ExponentialSmoothing(
                    series, trend='add', seasonal='add', seasonal_periods=sp
                ).fit(optimized=True)
            else:
                self.trend_model = ExponentialSmoothing(
                    series, trend='add'
                ).fit(optimized=True)
        except Exception:
            self.trend_model = ExponentialSmoothing(series).fit(optimized=True)

        self.is_trained = True
        self._feature_columns = feature_columns

        return {
            "model_type": self.MODEL_TYPE,
            "training_samples": len(X_train),
            "test_samples": len(X_test),
            "evaluation": "one_step_xgboost",
            "naive_mae": round(float(mean_absolute_error(y_test, X_test["price_lag_1"])), 2),
            "mse": round(rmse ** 2, 2),
            "mae": round(float(mae), 2),
            "rmse": round(rmse, 2),
            "features_used": feature_columns,
        }

    def predict(
        self,
        seed_data: List[Dict[str, Any]],
        news_data: List[Dict[str, Any]],  # noqa: ARG002
        forecast_period: int = 30,
        exchange_rates: List[Dict[str, Any]] | None = None,
        oil_prices: List[Dict[str, Any]] | None = None,
    ) -> Dict[str, Any]:
        if not self.is_trained:
            raise ValueError("Модель не обучена. Сначала выполните обучение.")

        df = self._prepare_data(seed_data, exchange_rates, oil_prices)
        current_date = df['date'].max()
        future_dates = [current_date + timedelta(days=i) for i in range(1, forecast_period + 1)]

        # HW прогноз
        hw_forecast = self.trend_model.forecast(forecast_period)
        hw_values   = hw_forecast.values
        residuals_std = float(np.std(self.trend_model.resid)) if hasattr(self.trend_model, 'resid') else float(df['price'].std() * 0.1)

        # Буфер последних 90 цен для рекурсивного обновления фичей
        price_buf = deque(df['price'].values[-90:], maxlen=90)

        # Последние известные значения — для будущих дат используем их как константы
        last_rate     = float(df['rate'].iloc[-1])
        last_oil      = float(df['oil'].iloc[-1])

        forecast_data = []
        upper_bound   = []
        lower_bound   = []

        for i, date in enumerate(future_dates):
            features = pd.DataFrame([self._features(date, price_buf, last_rate, last_oil)])
            xgb_pred = float(self.price_model.predict(features)[0])
            hw_pred = float(hw_values[i])

            # Доля тренда увеличивается с горизонтом прогноза
            weight   = 1.0 - (i / forecast_period) * 0.4
            combined = weight * xgb_pred + (1 - weight) * hw_pred

            # Обновляем буфер предсказанным значением
            price_buf.append(combined)

            z      = 1.96
            margin = z * residuals_std * np.sqrt(i + 1)

            forecast_data.append({
                "date":            date.strftime('%Y-%m-%d'),
                "predicted_price": round(combined, 2),
                "xgb_prediction":   round(xgb_pred, 2),
                "hw_prediction":   round(hw_pred, 2),
            })
            upper_bound.append(round(combined + margin, 2))
            lower_bound.append(round(combined - margin, 2))

        return {
            "forecast": forecast_data,
            "confidence_interval": {
                "upper_bound": upper_bound,
                "lower_bound": lower_bound,
            },
            "model_info": {
                "model_type":       self.MODEL_TYPE,
                "forecast_period":  forecast_period,
                "last_known_price": round(float(df['price'].iloc[-1]), 2),
                "last_known_date":  df['date'].iloc[-1].strftime('%Y-%m-%d'),
            },
        }

    def save_model(self, model_name: str = "price_predictor"):
        if not self.is_trained:
            raise ValueError("Модель не обучена.")
        path = os.path.join(self.model_storage_path, f"{model_name}.joblib")
        joblib.dump({
            'model':            self.price_model,
            'trend_model':      self.trend_model,
            'is_trained':       self.is_trained,
            'feature_columns':  getattr(self, '_feature_columns', []),
        }, path)
        return path

    def load_model(self, model_name: str = "price_predictor"):
        path = os.path.join(self.model_storage_path, f"{model_name}.joblib")
        if not os.path.exists(path):
            raise FileNotFoundError(f"Модель {path} не найдена")
        data = joblib.load(path)
        self.price_model      = data['model']
        self.trend_model      = data['trend_model']
        self.is_trained       = data['is_trained']
        self._feature_columns = data.get('feature_columns', [])
        return True
