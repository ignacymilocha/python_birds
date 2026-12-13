from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import pandas as pd
import matplotlib as plt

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
'''
Done:
    converted to dataframe
    sorted by utc time
    sudocode for count error
    Truncated values fixed, marked
    Fixed resets
    Count_error finished
    missing readings
    overlap removal
To do:    
    movement limiter
'''
df = pd.DataFrame({"UTC": dates, "local": local_dates, "counts": counts, "truncated": False, "reset": False, "filled": False})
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
def count_error(df, lookahead=2):
    '''
    '''
    for n in range(len(df)):
        if n != 0 and n != len(df) and df.loc[n, "counts"] < df.loc[n-1, "counts"]:
            if df.loc[n+1, "counts"] >= df.loc[n-1, "counts"]: 
                #This is for truncated value thing
                df.loc[n, "truncated"]=True
                df.loc[n, "counts"]=df.loc[n+1, "counts"]
            else:
                if n<=(len(df)-lookahead) and df.loc[n-1, "counts"]<=max(df.loc[n+1:n+lookahead, "counts"]):
                    #Flicker - treat as truncated value
                    df.loc[n,"truncated"]=True
                    df.loc[n,"counts"]=df.loc[n-1,"counts"]
                else:
                    #Reset
                    df.loc[n,"reset"]=True
                    last_good = df.loc[n-1, "counts"]
                    df.loc[n:, "counts"] += last_good - df.loc[n, "counts"]
    print(df["truncated"].value_counts())
    print(df["reset"].value_counts())

#This one looks for gaps in the time
def missing_readings(df):
    '''
    '''
    new_rows = []
    
    for n in range(1,len(df)):
        gap = (df.loc[n,"UTC"] - df.loc[n-1, "UTC"]).total_seconds()
        if gap > 180:
            missing_rows = round(gap/120)
            for k in range(1,missing_rows):
                t = df.loc[n-1, "UTC"] + timedelta(minutes=2*k)
                c = df.loc[n-1, "counts"]
                new_rows.append({"UTC":t, "counts": c, "filled":True})
    newdf = pd.DataFrame(new_rows)
    df = pd.concat([df,newdf], ignore_index=True)
    df = df.sort_values("UTC").reset_index(drop=True)
    print(df["filled"].value_counts())
    
def movement_limit(n):
    '''
    Limits the number of movements every minute to 4 to avoid biological errors.
    n - index of data.
    '''
    
    '''SUDOCODE:
    if currentcount-previouscount>8:
        currentcount-previouscount=8
    '''
#Loop for preprocessing stuff

df.plot(x="UTC", y="counts")
remove_overlaps(df)
df.plot(x="UTC", y="counts")
count_error(df)
df.plot(x="UTC", y="counts")
missing_readings(df)
df.plot(x="UTC", y="counts")

from datetime import datetime, timedelta
import pandas as pd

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