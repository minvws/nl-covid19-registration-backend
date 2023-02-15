import json
from datetime import date, datetime


def _handle(data):
    if isinstance(data, dict):
        for key in data:
            data[key] = _handle(data[key])  # Recursive...
    elif isinstance(data, list):
        for index, _ in enumerate(data):
            data[index] = _handle(data[index])  # Recursive...
    elif isinstance(data, date):
        data = data.strftime("%Y-%m-%d")
    elif isinstance(data, datetime):
        data = data.isoformat(timespec='seconds')
    return data


def dumps(data):
    data = _handle(data)
    return json.dumps(data)
