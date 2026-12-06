from datetime import datetime, timezone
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
#Loop for preprocessing stuff
for n in range(len(df)):
    count_error(n)
    missing_readings(n)
    movement_limit(n)
    