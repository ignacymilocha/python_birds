from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import pandas as pd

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
To do:
    
'''
df = pd.DataFrame({"UTC": dates, "local": local_dates, "counts": counts}).sort_values(by="UTC")
def count_error(n):
    '''
    Checks if the next count is less than the previous count. 
    If it is, then checks whether the count goes back to normal or if its reset.
    n - index of data. 
    '''
    
    ''' SUDOCODE:
    if count(n) < count(n-1):
        if count(n+1) >= count(n-1):
            count(n)=count(n-1)
        else:
            add count(n-1) to all future values
    '''

def missing_readings(n):
    '''
    Fixes missing measurements.
    If the gap is small, can just take average step needed to get to next measure value. 
    If large, assume nothing happens cuz we dont wanna make up data.
    n - index of data.
    '''
    
    '''SUDOCODE:
    if 2 minutes < currenttime-previoustime:
        if currenttime-previoustime < 1 hour:
            avg = Current_count+previous_count/(time intervals inbetween)
            Create time intervals inbetween, increasing by avg based on previous measured time.
        else:
            create time intervals between, count=last measured count
    '''
    
def movement_limit(n):
    '''
    Limits the number of movements every minute to 4 to avoid biological errors.
    n - index of data.
    '''
    
    '''SUDOCODE:
    if currentcount-previouscount>8:
        currentcount-previouscount=8
    '''

#Loop for preprocessing stuff (I commented it out for debugging purposes because it just didnt do anything - Ignacy)
'''
for n in range(len(df)):
    count_error(n)
    missing_readings(n)
    movement_limit(n)'''

# task 4
def prompt_user_for_window(default_start_date="2015-03-01", default_num_days=3, default_interval="hour"):
    """Ask the user which start date, number of days, and time interval to use."""
    allowed_intervals = ("hour", "day", "week")

    typed_date = input(
        f"Enter start date (YYYY-MM-DD) [{default_start_date}]: "
    ).strip()
    start_date = datetime.strptime(typed_date or default_start_date, "%Y-%m-%d").date()

    typed_days = input(f"Enter number of days [{default_num_days}]: ").strip()
    num_days = int(typed_days) if typed_days else default_num_days
    if num_days < 1:
        raise ValueError("Number of days must be at least 1.")

    interval = (
        input(f"Enter interval (hour, day, week) [{default_interval}]: ")
        .strip()
        .lower()
        or default_interval
    )
    if interval not in allowed_intervals:
        raise ValueError(f"Interval must be one of {allowed_intervals}.")

    return start_date, num_days, interval

def get_interval_counts_df(df, start_date, num_days, interval):
    tz = df["local"].dt.tz

    match interval:
        case "hour":
            step = timedelta(hours=1)
        case "day":
            step = timedelta(days=1)
        case "week":
            step = timedelta(days=7)
        case _:
            raise ValueError("Interval must be 'hour', 'day', or 'week'")

    window_start = pd.Timestamp(
        year=start_date.year,
        month=start_date.month,
        day=start_date.day,
        hour=0,
        minute=0,
        second=0,
        tz=tz,
    )
    window_end = window_start + timedelta(days=num_days)

    # Assuming df is already sorted by time
    df["step_counts"] = df["counts"].diff().fillna(0)

    # If a counter reset or dipped, don't let a negative jump subtract movements
    df["step_counts"] = df["step_counts"].clip(lower=0)

    # Keep only rows inside the chosen date window
    in_window = df[(df["local"] >= window_start) & (df["local"] < window_end)]

    interval_times = []
    interval_totals = []

    current_interval = window_start
    while current_interval < window_end:
        current_end = min(current_interval + step, window_end)

        part_of_bin = (in_window["local"] >= current_interval) & (in_window["local"] < current_end)
        total = int(in_window.loc[part_of_bin, "step_counts"].sum())

        interval_times.append(current_interval)
        interval_totals.append(total)
        current_interval += step

    return interval_times, interval_totals

# Ask the user for start date, number of days, and interval ("hour", "day", or "week")
start_date, num_days, interval = prompt_user_for_window()

# Compute the bin start timestamps and movement totals for that window
interval_times, interval_totals = get_interval_counts_df(
    df,
    start_date,
    num_days,
    interval=interval,
)