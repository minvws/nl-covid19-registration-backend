import json
from datetime import date, datetime

def _handle(data):
    if type(data) == dict:
        for key in data:
            data[key] = _handle(data[key]) # Recursive...
    elif type(data) == list:
        for index in range(len(data)):
            data[index] = _handle(data[index]) # Recursive...
    elif type(data) == date:
        data = data.strftime("%Y-%m-%d")
    elif type(data) == datetime:
        data = data.isoformat(timespec='seconds')
    return data

def dumps(data):
    data = _handle(data)
    return json.dumps(data)
