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