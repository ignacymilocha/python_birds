# -*- coding: utf-8 -*-
"""
Created on Sun Dec 13 13:31:05 2026

@author: LENOVO
"""

from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import pandas as pd
import matplotlib.pyplot as plt
from astral import LocationInfo
from astral.sun import sun

# Task 1 - Ariv
with open("bird_jan25jan16.txt", "r") as f:   # "r" = read mode
    data = f.read().split()  # whole file as one string, split at spaces/newlines
                             # -> [date, time, count, date, time, count, ...]

dates = []
counts = []

for i in range(0, len(data), 3):  # one reading = 3 entries: i date, i+1 time, i+2 count
    date = datetime.strptime(data[i] + " " + data[i+1], "%Y-%m-%d %H:%M:%S.%f")
    # strptime turns the text into a datetime; the format string describes the text
    dates.append(date.replace(tzinfo=timezone.utc))  # label the time as UTC (time itself unchanged)
    counts.append(int(data[i+2]))  # count is text, e.g. string= "70" -> 70 =integer

# Task 2 - Ariv
local_dates = []

for date in dates:
    local_dates.append(date.astimezone(ZoneInfo("Europe/Stockholm")))
    # converts UTC to Swedish time: UTC+1 in winter, UTC+2 in summer
