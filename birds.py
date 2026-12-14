from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import pandas as pd
import matplotlib as plt
import numpy as np

# Task 1 - Ariv
with open("bird_jan25jan16.txt", "r") as f:
    data = f.read().split()

dates = []
counts = []

for i in range(0, len(data), 3):
    date = datetime.strptime(data[i] + " " + data[i+1], "%Y-%m-%d %H:%M:%S.%f")
    dates.append(date.replace(tzinfo=timezone.utc))
    counts.append(int(data[i+2]))

# Task 2 - Ariv
local_dates = []

for date in dates:
    local_dates.append(date.astimezone(ZoneInfo("Europe/Stockholm")))

# Task 3
df = pd.DataFrame({"UTC": dates, "local": local_dates, "counts": counts,"movements":0, "truncated": False, "reset": False, "filled": False, "after_gap":False, "capped":False})
#Removes overlaps
def remove_overlaps(df):
    '''
    Removes overlapping blocks of data and then sorts and stuff.
    '''
    t = df["UTC"]
    timetravel = (t.shift(1)-t).dt.total_seconds() > 300
    keep = pd.Series(True, index=df.index)
    for n in df.index[timetravel]:
        j = n-1
        while (j)>=0 and t[j]>= t[n]:
            keep[j] = False
            j -= 1
    df.drop(index=df.index[~keep], inplace=True)
    df.sort_values(by="UTC", inplace=True)
    df.reset_index(drop=True, inplace=True)

#This one handles truncated values and resets
def count_error(df):
    '''
    Checks for truncated values and resets, then fixes accordingly.
    '''
    for n in range(1,len(df)-1):
        if n != 0 and df.loc[n, "counts"] < df.loc[n-1, "counts"]:
            if df.loc[n+1, "counts"] >= df.loc[n-1, "counts"]: 
                #This is for truncated value thing
                df.loc[n, "truncated"]=True
                df.loc[n, "counts"]=df.loc[n+1, "counts"]
            else:
                #Reset
                df.loc[n,"reset"]=True
                last_good = df.loc[n-1, "counts"]
                df.loc[n:, "counts"] += last_good - df.loc[n, "counts"]

#This one looks for gaps in the time
def missing_readings(df):
    '''
    Checks for gaps in the UTC time, then fills if the gap is larger than 3 minutes with 2 minute segments, copying over the values from the previous "good" value.
    '''
    new_rows = []
    
    for n in range(1,len(df)):
        gap = (df.loc[n,"UTC"] - df.loc[n-1, "UTC"]).total_seconds()
        if gap > 180:
            missing_rows = round(gap/120)
            df.loc[n, "after_gap"]=True
            for k in range(1,missing_rows):
                t = df.loc[n-1, "UTC"] + timedelta(minutes=2*k)
                c = df.loc[n-1, "counts"]
                new_rows.append({"UTC":t, "counts": c, "movements": 0, "filled":True, "local": t.astimezone(ZoneInfo("Europe/Stockholm")), "truncated":False, "reset":False, "after_gap":False, "capped": False})
    newdf = pd.DataFrame(new_rows)
    df = pd.concat([df,newdf], ignore_index=True)
    df = df.sort_values("UTC").reset_index(drop=True)
    return df
    
def movement_limit(df):
    '''
    Detects when movements exceed 8 per 2 minutes, then records the excess in a list and removes it cumulitavly from future of counts and movements.
    Originally tried a for loop, way too slow so switched to this.
    '''
    movement = df["counts"].diff().fillna(0)
    fat_movement = (movement>8) & (df["after_gap"]==False)
    excess = (movement-8).where(fat_movement, 0)
    
    df["capped"] = fat_movement
    df["counts"] = (df["counts"] - excess.cumsum()).astype(int)
    df["movements"] = (movement-excess).astype(int)

#Running the reprocessing stuff and printing stats
remove_overlaps(df)
count_error(df)
df = missing_readings(df)
movement_limit(df)
print(df["truncated"].value_counts())
print(df["reset"].value_counts())
print(df["filled"].value_counts())
print(df["capped"].value_counts())
    '''SUDOCODE:
    if currentcount-previouscount>8:
        currentcount-previouscount=8
    '''
#Loop for preprocessing stuff
for n in range(len(df)):
    count_error(n)
    missing_readings(n)
    movement_limit(n)

# task 4 - Ignacy
def user_prompt(default_start_date="2015-01-25", default_end_date=None, default_num_days=3, default_interval="hour"):
    possible_intervals = ("hour", "hours", "day", "days", "week", "weeks", "month", "months")

    typed_date = input(f"Enter start date (YYYY-MM-DD) [default: {default_start_date}]: ").strip() # ask for start date
    start_date = datetime.strptime(typed_date or default_start_date, "%Y-%m-%d").date() # turn start date into a timestamp

    length = input(f"For how long? (YYYY-MM-DD or # days/weeks/months) [default: {default_num_days} days]: ").strip()

    if not length:
        end_date = start_date + timedelta(days=default_num_days)
    elif "-" in length:
        end_date = datetime.strptime(length, "%Y-%m-%d").date()
        if (end_date - start_date).days < 1:
            raise ValueError("End date must be after start date.")
    else:
        length_parts = length.split()
        
        value = int(length_parts[0]) if length_parts[0].isdigit() else 1 # of days/weeks/months
        
        if len(length_parts) > 1: # some fancy stuff no one asked for
            unit = length_parts[1].lower()
        elif length_parts[0].lower() in ("day", "week", "month"):
            unit = length_parts[0].lower()
        else:
            unit = "days"  

        match unit:
            case "day" | "days" | "d":
                end_date = start_date + pd.DateOffset(days=value)
            case "week" | "weeks" | "w":
                end_date = start_date + pd.DateOffset(weeks=value)
            case "month" | "months" | "m":
                end_date = start_date + pd.DateOffset(months=value)
            case _:
                raise ValueError("Invalid time unit. Use 'days', 'weeks', or 'months'.")
        end_date = end_date.date()  # convert back to date object
        if (end_date - start_date).days < 1:
            raise ValueError("End date must be after start date.")

    interval = input(f"Enter interval (hour/day/week/month) [default: {default_interval}]: ").strip().lower() or default_interval
    if interval not in possible_intervals:
        raise ValueError(f"Interval must be one of {possible_intervals}.")

    return start_date, end_date, interval

def interval_data(df, start_date, end_date, interval):
    timezone = df["local"].dt.tz

    match interval:
        case "hour" | "hours" | "h":
            step = pd.DateOffset(hours=1)
        case "day" | "days" | "d":
            step = pd.DateOffset(days=1)
        case "week" | "weeks" | "w":
            step = pd.DateOffset(weeks=1)
        case "month" | "months" | "m":
            step = pd.DateOffset(months=1) 
        case _:
            raise ValueError("Interval must be 'hour', 'day', 'week', or 'month'")

    window_start = pd.Timestamp(start_date, tz=timezone).normalize()  # start at midnight
    window_end = pd.Timestamp(end_date, tz=timezone).normalize()  # end at midnight

    # Assuming df is already sorted by time
    df["step_counts"] = df["counts"].diff().fillna(0).clip(lower=0)  # calculate step counts

    # trim the dataframe to only include rows we need
    in_window = df[(df["local"] >= window_start) & (df["local"] < window_end)]

    interval_times = []
    interval_totals = []

    interval_start = window_start
    next_interval = interval_start + step
    
    while next_interval <= window_end:
        interval_end = min(next_interval, window_end) # so that it doesnt overshoot (not really relevant here bc im "rounding down" the window end)

        part_of_bin = (in_window["local"] >= interval_start) & (in_window["local"] < interval_end)
        total = int(in_window.loc[part_of_bin, "step_counts"].sum())

        interval_times.append(interval_start)
        interval_totals.append(total)
        
        interval_start = next_interval
        next_interval += step

    return interval_times, interval_totals

# ask user for info
start_date, end_date, interval = user_prompt()

# set interval times and sums
interval_times, interval_totals = interval_data(
    df,
    start_date,
    end_date,
    interval=interval,
)



# Task 7 - Ariv
import matplotlib.pyplot as pyplot

bird = df.set_index("UTC")
movements = bird["movements"].where(~bird["filled"] & ~bird["after_gap"])

# Estimate hourly activity
hourly = movements.resample("h").mean() * 30
hourly = hourly.where(movements.resample("h").count() >= 20)

# Activity heatmap
local = hourly.tz_convert("Europe/Stockholm")
heatmap = local.groupby([local.index.hour, local.index.date]).mean().unstack()

pyplot.figure(figsize=(12, 5))
pyplot.imshow(heatmap, aspect="auto", origin="lower", cmap="inferno", interpolation="nearest")
pyplot.colorbar(label="Estimated movements per hour")

days = pd.to_datetime(heatmap.columns)
months = np.where(days.day == 1)[0]

pyplot.xticks(months, days[months].strftime("%b"))
pyplot.yticks(range(0, 24, 3))
pyplot.xlabel("Month")
pyplot.ylabel("Hour")
pyplot.title("Bird activity throughout the year")
pyplot.show()

# Fourier analysis
spectra = []

for i in range(0, len(hourly) - 167, 168):
    week = hourly.iloc[i:i+168].interpolate(limit=2, limit_area="inside")

    if week.isna().any():
        continue

    values = week.to_numpy() - week.mean()
    fft = np.fft.rfft(values * np.hanning(168))
    spectra.append(np.abs(fft)**2)

frequencies = np.fft.rfftfreq(168, d=1/24)

if spectra:
    pyplot.figure()
    pyplot.plot(frequencies, np.mean(spectra, axis=0))
    pyplot.xlim(0, 6)
    pyplot.xlabel("Frequency (cycles per day)")
    pyplot.ylabel("Spectral power")
    pyplot.title("Fourier analysis of bird activity")
    pyplot.grid()
    pyplot.show()
else:
    print("Insufficient valid data")
