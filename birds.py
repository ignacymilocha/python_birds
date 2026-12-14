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

