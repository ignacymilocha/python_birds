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
