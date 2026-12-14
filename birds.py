from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import pandas as pd
matplotlib.pyplot as plt
import numpy as np
from astral import LocationInfo
from astral.sun import sun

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
    
    #check that time only moves forward and no timestamps appear twice
    assert df["UTC"].is_monotonic_increasing
    assert not df["UTC"].duplicated().any()
    #failure of either means overlapping or repeated data is still there and therefore comparisons between neighboring rows are invalid

#This one handles truncated values and resets

def count_error(df):
    '''
    Checks for truncated values and resets, then fixes accordingly.
    '''
    before = df["counts"].copy() #save copy of the count before it is processed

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
   #check that each count is at least equal to the previous one
    assert (df["counts"].diff().dropna() >= 0).all()
   #failure means a truncation or reset was left unfixed
   #check that every row marked as reset previously had a value of 0
    assert (before[df["reset"]] == 0).all()
   #failure means a truncation might have been treated as a reset inflating all subsequent counts 

#This one looks for gaps in the time
def missing_readings(df):
    '''
    Checks for gaps in the UTC time, then fills if the gap is larger than 3 minutes with 2 minute segments, copying over the values from the previous "good" value.
    '''
    rows_before = len(df) #save number of rows before the filling begins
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
    #check that the number of readings marked for filling is the same as the number of readings filled 
    assert (~df["filled"]).sum() == rows_before
    #failure means real data was removed/duplicated/not marked as new while being filled
    #check that the longest time between two readings is no more than 3 minutes
    assert df["UTC"].diff().max() <= pd.Timedelta(seconds=180)
    #failure means that we left at least one gap unfilled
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
    #check that all filled rows have 0 movements
    assert (df.loc[df["filled"], "movements"] == 0).all()
    #failure means the made-up readings erroneously added bird activity
    #check that no reading has more than 8 movements ignoring the first reading after marked gaps
    assert df.loc[~df["after_gap"], "movements"].max() <= 8
    #failure means the limit of 4 movements /min wasn't correctly applied in all readings

#Running the reprocessing stuff and printing stats
remove_overlaps(df)
count_error(df)
df = missing_readings(df)
movement_limit(df)
print(df["truncated"].value_counts())
print(df["reset"].value_counts())
print(df["filled"].value_counts())
print(df["capped"].value_counts())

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


#TASK5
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
            if interval_times[i].hour == 0: #midnight: only the date (month-day), as in the example plot
                tick_positions.append(i)
                tick_labels.append(interval_times[i].strftime("%m-%d")) #strftime: time -> text (inverse of strptime)
            elif interval_times[i].hour % 3 == 0: #every 3rd hour: 03, 06, 09, ..., as in the example plot
                tick_positions.append(i)
                tick_labels.append(interval_times[i].strftime("%H")) #only the hour, no date
    else: #day or week: only dates
        k = n//10 + 1 #label every k-th bar, so at most 10 labels (readability)
        #+1: for n < 10, n//10 = 0 and range() cannot have step 0
        for i in range(0, n, k): #0, k, 2k, ... (same idea as task 1)
            tick_positions.append(i)
            tick_labels.append(interval_times[i].strftime("%Y-%m-%d"))
    return tick_positions, tick_labels


def plot_intervals(interval_times, interval_totals, interval):
    """
    Bar plot of the movements in every interval.

    Bar number i is centred at x = i, so the x-axis counts the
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
        #draws the bars: bar i at x = i with height interval_totals[i]; label is the legend text

        tick_positions, tick_labels = make_tick_labels(interval_times, interval)
        #where the ticks go and what text they show (unpacks the two returned lists)
        if interval == "hour":
            plt.gca().set_xticks(tick_positions, labels=tick_labels, rotation=90) #vertical labels so they don't overlap
        else:
            plt.gca().set_xticks(tick_positions, labels=tick_labels)
        plt.gca().set(xlim=(-1, n)) #"zooms in" on the bars: x from -1 to n, small margin on both sides
        plt.ylabel(f"In/out movements per {interval}")
        plt.title("Nesting box activities, Södra Sandby, Garage")



#TASK6
#Approximate position of the nesting box: Södra Sandby, latitude 55.72, longitude 13.35
place = LocationInfo("Södra Sandby", "Sweden", "Europe/Stockholm", 55.72, 13.35)
#LocationInfo(name, region, time zone, latitude, longitude)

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
    #place.observer: the position (latitude, longitude) stored in place
    #sun() returns a dictionary with the keys 'dawn', 'sunrise', 'noon', 'sunset', 'dusk'
    return s["sunrise"], s["sunset"] #the values stored under these two keys



def plot_nights(interval_times, interval_totals):
    """
    Hourly plot: draws a grey bar behind every hour that is at night.

    An hour counts as night if its middle (start + 30 minutes) is before
    sunrise or after sunset on that day.
    """
    n = len(interval_times)
    height = max(interval_totals) #grey bars go up to the highest blue bar
    if height == 0: #height 0 wouldn't be visible, so we use 1 instead
        height = 1
    x_values = []
    night_values = []
    for i in range(n):
        middle = interval_times[i] + timedelta(minutes=30) #middle of hour bin i
        sunrise, sunset = sunrise_sunset(middle.date()) #sunrise and sunset of that day (unpacked tuple)
        x_values.append(i) #same x-value as blue bar i
        if middle < sunrise or middle > sunset: #night
            night_values.append(height)
        else: #day
            night_values.append(0) #height 0: no grey bar, background stays white
    #width=1 so the grey bars touch, alpha=0.3: 30% opaque, zorder=0 puts them behind the blue bars
    plt.bar(x_values, night_values, width=1, color="grey", alpha=0.3, zorder=0, label="night")
    plt.legend(loc=2) #legend in the upper left corner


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
        sunrise, sunset = sunrise_sunset(interval_times[i].date()) #first day of bin i
        x_values.append(i) #same x-value as bar i in the plot above
        daylight_hours.append((sunset - sunrise).total_seconds()/3600)
        #sunset - sunrise is a timedelta; in seconds, divided by 3600 -> hours
    plt.plot(x_values, daylight_hours, "green", label="hours of daylight")
    tick_positions, tick_labels = make_tick_labels(interval_times, "day") #"day": dates only, also for weeks
    plt.gca().set_xticks(tick_positions, labels=tick_labels)
    plt.gca().set(xlim=(-1, n), ylim=(0, 24)) #same x-range as the bars; a day has at most 24 hours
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






# Task 7: equipment failure vs. time and bird activity
day = df["local"].dt.date                                   # using local time
missing = df.groupby(day)["filled"].mean() * 100            # % of rows filled in/day

real = df[~df["filled"] & ~df["after_gap"]]                 # skip filled and after-gap rows
activity = (real.groupby(real["local"].dt.date)             # group normal rows by date
            ["movements"].mean() * 30)                      # avg per reading x 30 = per hour

daily = pd.DataFrame({"missing": missing,                   # one row per day
                      "activity": activity}).dropna()       # drop days lacking a value
daily.index = pd.to_datetime(daily.index)                   # make dates formattable

monthly = daily.groupby(                                    # group the days
    daily.index.strftime("%Y-%m")).mean()                   # by month and average them

axes = monthly.plot(kind="bar",                             # bar charts
                    subplots=True,                          # one panel per column
                    legend=False,                           # titles replace the legend
                    title=["Missing readings (%)",          # top panel title
                           "Bird movements per hour"])      # bottom panel title
axes[-1].set_xlabel("")                                     # remove the "local" label
axes[0].figure.savefig("task7.png",                         # save the whole figure
                       bbox_inches="tight")                 # don't cut off labels

correlation = daily["missing"].rank().corr(                 # rank the missing values
    daily["activity"].rank())                               # compare with ranked activity
print("Correlation between missing readings and activity:",
      round(correlation, 2))                                # show with 2 decimals



# Task 7 - Ariv (Seasonal and Periodic Activity Analysis)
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
