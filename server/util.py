import json
import pickle
import warnings
from pathlib import Path

import numpy as np

__locations = None
__data_columns = None
__model = None
__location_cache = None

BASE_DIR = Path(__file__).resolve().parent
ARTIFACTS_DIR = BASE_DIR / "artifacts"


def get_estimated_price(location, sqft, bhk, bath):
    try:
        loc_index = __data_columns.index(location.lower())
    except ValueError:
        loc_index = -1

    x = np.zeros(len(__data_columns))
    x[0] = sqft
    x[1] = bath
    x[2] = bhk
    if loc_index >= 0:
        x[loc_index] = 1

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        prediction = float(__model.predict([x])[0])

    return round(max(prediction, 0), 2)


def get_price_breakdown(location, total_sqft, bhk, bath, down_payment_percent=20, interest_rate=8.5, tenure_years=20):
    estimated_price = get_estimated_price(location, total_sqft, bhk, bath)
    total_price_inr = estimated_price * 100000
    price_per_sqft = round(total_price_inr / total_sqft, 2)
    loan_amount = total_price_inr * (1 - down_payment_percent / 100)
    monthly_rate = interest_rate / 100 / 12
    months = tenure_years * 12

    if monthly_rate == 0:
        monthly_emi = loan_amount / months
    else:
        monthly_emi = loan_amount * monthly_rate * ((1 + monthly_rate) ** months) / (((1 + monthly_rate) ** months) - 1)

    return {
        "estimated_price": estimated_price,
        "total_price_inr": round(total_price_inr, 2),
        "price_per_sqft": price_per_sqft,
        "monthly_emi": round(monthly_emi, 2),
        "loan_amount": round(loan_amount, 2),
        "down_payment": round(total_price_inr - loan_amount, 2),
        "assumptions": {
            "down_payment_percent": down_payment_percent,
            "interest_rate": interest_rate,
            "tenure_years": tenure_years
        }
    }


def get_location_insights():
    global __location_cache

    if __location_cache is not None:
        return __location_cache

    insights = []
    for location in __locations:
        price = get_estimated_price(location, 1000, 2, 2)
        if price <= 0:
            continue
        insights.append({
            "location": location,
            "sample_price": price,
            "sample_price_per_sqft": round(price * 100000 / 1000, 2)
        })

    ranked = sorted(insights, key=lambda item: item["sample_price"])
    prices = [item["sample_price"] for item in ranked]
    __location_cache = {
        "location_count": len(__locations),
        "sample_home": {
            "total_sqft": 1000,
            "bhk": 2,
            "bath": 2
        },
        "average_sample_price": round(float(np.mean(prices)), 2),
        "affordable_locations": ranked[:8],
        "premium_locations": ranked[-8:][::-1]
    }
    return __location_cache


def load_saved_artifacts():
    print("loading saved artifacts...start")
    global __data_columns
    global __locations

    with open(ARTIFACTS_DIR / "columns.json", "r") as f:
        __data_columns = json.load(f)['data_columns']
        __locations = __data_columns[3:]  # first 3 columns are sqft, bath, bhk

    global __model
    if __model is None:
        with open(ARTIFACTS_DIR / "banglore_home_prices_model.pickle", "rb") as f:
            __model = pickle.load(f)
    print("loading saved artifacts...done")


def get_location_names():
    return __locations


def get_data_columns():
    return __data_columns


if __name__ == '__main__':
    load_saved_artifacts()
    print(get_location_names())
    print(get_estimated_price('1st Phase JP Nagar',1000, 3, 3))
    print(get_estimated_price('1st Phase JP Nagar', 1000, 2, 2))
    print(get_estimated_price('Kalhalli', 1000, 2, 2)) # other location
    print(get_estimated_price('Ejipura', 1000, 2, 2))  # other location
