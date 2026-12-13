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

from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import pandas as pd
import matplotlib.pyplot as plt
from astral import LocationInfo
from astral.sun import sun

#TASK 5 - Lorant
def make_tick_labels(interval_times, interval):
    """
    Make the positions and the labels of the ticks on the x-axis.

    Parameters
    ----------
    interval_times : list
        Start time of every interval (output of task 4).
    interval : str
        "hour", "day" or "week".

    Returns
    -------
    tick_positions : list of int
        x-values where a tick is placed.
    tick_labels : list of str
        The text written at each tick.
    """
    n = len(interval_times)
    tick_positions = []
    tick_labels = []
    if interval == "hour":
        for i in range(n):
            if interval_times[i].hour == 0: #midnight: write the date (month-day)
                tick_positions.append(i)
                tick_labels.append(interval_times[i].strftime("%m-%d"))
            elif interval_times[i].hour % 3 == 0: #every 3rd hour: 03, 06, 09, ...
                tick_positions.append(i)
                tick_labels.append(interval_times[i].strftime("%H"))
    else: #day or week: only dates, about 10 of them
        k = n//10 + 1 #step between the labels
        for i in range(0, n, k):
            tick_positions.append(i)
            tick_labels.append(interval_times[i].strftime("%Y-%m-%d"))
    return tick_positions, tick_labels


def plot_intervals(interval_times, interval_totals, interval):
    """
    Bar plot of the movements in every interval.

    Bar number i is drawn from x = i to x = i+1, so the x-axis counts the
    intervals. The dates (and hours) are then written as tick labels.

    Parameters
    ----------
    interval_times : list
        Start time of every interval (output of task 4).
    interval_totals : list of int
        Number of movements in every interval (output of task 4).
    interval : str
        "hour", "day" or "week".

    Raises
    ------
    ValueError
        If the two lists do not have the same length or are empty.
    """
    if len(interval_times) != len(interval_totals) or len(interval_times) == 0:
        raise ValueError ("interval_times and interval_totals must have the same, nonzero length")
    else:
        n = len(interval_totals)
        x_values = []
        for i in range(n): #x-values 0,1,...,n-1, one for every interval
            x_values.append(i)

        plt.bar(x_values, interval_totals, label=f"movements per {interval}")

        tick_positions, tick_labels = make_tick_labels(interval_times, interval)
        if interval == "hour":
            plt.gca().set_xticks(tick_positions, labels=tick_labels, rotation=90) #vertical labels so they don't overlap
        else:
            plt.gca().set_xticks(tick_positions, labels=tick_labels)
        plt.gca().set(xlim=(-1, n)) #"zooms in" on the bars
        plt.ylabel(f"In/out movements per {interval}")
        plt.title("Nesting box activities, Södra Sandby, Garage")


#TASK6 - Lorant
#Approximate position of the nesting box: Södra Sandby, latitude 55.72, longitude 13.35
place = LocationInfo("Södra Sandby", "Sweden", "Europe/Stockholm", 55.72, 13.35)

def sunrise_sunset(day):
    """
    Sunrise and sunset in local time for one day, computed with astral.

    Parameters
    ----------
    day : datetime.date
        The day.

    Returns
    -------
    tuple
        (sunrise, sunset) as datetime objects.
    """
    s = sun(place.observer, date=day, tzinfo=ZoneInfo("Europe/Stockholm"))
    return s["sunrise"], s["sunset"]


def plot_nights(interval_times, interval_totals):
    """
    Hourly plot: draws a grey bar behind every hour that is at night.

    An hour counts as night if its middle (start + 30 minutes) is before
    sunrise or after sunset on that day.
    """
    n = len(interval_times)
    height = max(interval_totals) #grey bars go up to the highest blue bar
    if height == 0:
        height = 1
    x_values = []
    night_values = []
    for i in range(n):
        middle = interval_times[i] + timedelta(minutes=30)
        sunrise, sunset = sunrise_sunset(middle.date())
        x_values.append(i)
        if middle < sunrise or middle > sunset: #night
            night_values.append(height)
        else: #day
            night_values.append(0)
    #width=1 so the grey bars touch, zorder=0 puts them behind the blue bars
    plt.bar(x_values, night_values, width=1, color="grey", alpha=0.3, zorder=0, label="night")
    plt.legend(loc=2) #places label in top left corner


def plot_daylight(interval_times):
    """
    Day or week plot: one bar is a whole day (or week), so nights cannot be
    shaded. Instead we plot the hours of daylight (sunrise to sunset) on the
    first day of every interval, using the same x-values as the bars.
    """
    n = len(interval_times)
    x_values = []
    daylight_hours = []
    for i in range(n):
        sunrise, sunset = sunrise_sunset(interval_times[i].date())
        x_values.append(i) #same x-value as bar i
        daylight_hours.append((sunset - sunrise).total_seconds()/3600)
    plt.plot(x_values, daylight_hours, "green", label="hours of daylight")
    tick_positions, tick_labels = make_tick_labels(interval_times, "day")
    plt.gca().set_xticks(tick_positions, labels=tick_labels)
    plt.gca().set(xlim=(-1, n), ylim=(0, 24)) #a day has at most 24 hours
    plt.xlabel("date")
    plt.ylabel("hours of daylight")
    plt.legend(loc=2)


#The plots
#hour: one plot, the grey bars show the nights.
#day/week: two plots, the bottom one shows how the day length changes.
if interval == "hour":
    plt.figure(figsize=(10,5))
    plot_intervals(interval_times, interval_totals, interval)
    plot_nights(interval_times, interval_totals)
else:
    plt.figure(figsize=(12,8))
    plt.subplot(211) #2 rows and 1 column, first spot
    plot_intervals(interval_times, interval_totals, interval)
    plt.subplot(212) #second spot
    plot_daylight(interval_times)
plt.show()