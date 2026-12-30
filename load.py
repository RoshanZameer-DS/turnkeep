"""Read the BTS month into legs. Carrier codes are replaced here, so they never reach any output."""
import pandas as pd

ZIP = "data/ontime_2026_10.zip"
COLS = ["DayofMonth", "Reporting_Airline", "Tail_Number", "Flight_Number_Reporting_Airline", "Origin", "Dest",
        "CRSDepTime", "CRSArrTime", "DepDelay", "ArrDelay", "Cancelled", "Diverted"]


def clock(t):
    return t // 100 * 60 + t % 100


def load(path=ZIP):
    import zipfile
    with zipfile.ZipFile(path) as z, z.open(next(n for n in z.namelist() if n.endswith(".csv"))) as f:
        r = pd.read_csv(f, usecols=COLS, encoding="latin-1")
    r = r[(r.Cancelled == 0) & (r.Diverted == 0)].dropna(subset=["Tail_Number", "DepDelay", "ArrDelay"])
    order = r.Reporting_Airline.value_counts().index
    names = {c: f"Carrier {i:02d}" for i, c in enumerate(order, 1)}
    day = (r.DayofMonth - 1) * 1440
    dep, arr = day + clock(r.CRSDepTime), day + clock(r.CRSArrTime)
    arr = arr.where(arr > dep - 180, arr + 1440)  # lands after midnight
    return pd.DataFrame({"tail": r.Tail_Number, "carrier": r.Reporting_Airline.map(names), "origin": r.Origin,
                         "dest": r.Dest, "day": r.DayofMonth, "dep": dep, "arr": arr, "dep_delay": r.DepDelay,
                         "arr_delay": r.ArrDelay, "flt": r.Flight_Number_Reporting_Airline})
