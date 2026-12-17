import math

FIELDS = ("hr", "resp", "spo2", "pulse")


def clean(values):
    result = {}
    for key, value in zip(FIELDS, values, strict=True):
        try:
            number = float(value)
        except (TypeError, ValueError):
            number = math.nan
        ceiling = 100 if key == "spo2" else 300
        result[key] = number if 0 < number <= ceiling else None
    return result


def alerts(row):
    rules = {"hr": (50, 110), "resp": (9, 25), "spo2": (94, 100),
             "pulse": (50, 110)}
    return ",".join(k for k, (low, high) in rules.items()
                    if row[k] is not None and not low <= row[k] <= high)
