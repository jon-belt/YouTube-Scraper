import os
import pandas as pd
from datetime import datetime, timedelta, timezone
from googleapiclient.discovery import build
from key import key  #API key stored in key.py
import isodate

# --- CONSTANTS & SETUP ---
apiKey = key
youtube = build("youtube", "v3", developerKey=apiKey)
longformCPM = 1.5   # avg USD per 1k views from longform content
shortsCPM = 0.05    # avg USD per 1k views from Shorts
maxDays = 365   # max age at 1 year for active view estimation


# --- FUNCTIONS ---
def search_videos(keyword, max_results=50):
    #Search for videos by keyword and return channel id and name
    print("Searching for videos about ",keyword,"...")

    #API request, retreiving most viewed videos matching keyword
    response = youtube.search().list(
        part="snippet",
        q=keyword,
        type="video",
        maxResults=max_results,
        order="viewCount"
    ).execute()

    #Unique channels from videos, in list 'videos'
    videos = response.get("items", [])
    channels = {}   #initalises empty dict

    for item in videos:
        channel_id = item["snippet"]["channelId"]
        channel_name = item["snippet"]["channelTitle"]
        channels[channel_id] = channel_name  # store unique channels only

    print("Found ",{len(channels)}," unique channels from ",{len(videos)}," videos.")
    return channels
  

def check_shorts(channel_id):
    # TRUE if channel primarily posts shorts over longform

    #Take sample of recent videos
    try:
        response = youtube.search().list(
            part="snippet",
            channelId=channel_id,
            type="video",
            order="date",
            maxResults=25
        ).execute()

        #loop to count shorts
        video_ids = [item["id"]["videoId"] for item in response.get("items", [])]
        if not video_ids:
            return False

        #Get video details to check durations
        details = youtube.videos().list(
            part="contentDetails",
            id=",".join(video_ids)
        ).execute()

        short_videos = 0
        #for videos in video details, check duration
        for v in details.get("items", []):
            duration = v["contentDetails"]["duration"]
            seconds = isodate.parse_duration(duration).total_seconds()
            #assume shorts are >= 60s
            if seconds <= 60:
                short_videos += 1

        short_ratio = short_videos / len(details["items"])
        return short_ratio >= 0.5
    except Exception as e:
        print("Error checking Shorts")
        return False


def channel_stats(channels):
    print("Fetching channel statistics...")
    stats = []

    #Process channel ID's
    #Use 50 due to API limits, 1 channel per request is worth the same API usage as 50 channels.  So why not? :)
    ids = list(channels.keys())
    for i in range(0, len(ids), 50):
        response = youtube.channels().list(
            part="snippet,statistics",
            id=",".join(ids[i:i+50])
        ).execute()

        #nested loop to extract individual channel stats
        for item in response.get("items", []):
            snippet = item["snippet"]
            s = item["statistics"]

            channel_id = item["id"]
            makes_shorts = check_shorts(channel_id)

            #Stats = channel ID, Name, channel creation date, total views, and if they're primarily shorts

            stats.append({
                "channel_id": channel_id,
                "channel_name": snippet["title"],
                "channel_creation_date": snippet["publishedAt"],
                "total_views": int(s.get("viewCount", 0)),
                "makes_shorts": makes_shorts
            })

    print("Retrieved statistics for ",len(stats)," channels.")
    return stats


def monthly_estimate(stats):
    print("Estimating monthly revenue...")
    revenueList = []

    for c in stats:
        created_date = datetime.fromisoformat(c["channel_creation_date"].replace("Z", "+00:00"))
        age_days = max((datetime.now(timezone.utc) - created_date).days, 1)
        active_days = min(age_days, maxDays)  #max at 1 year for active view estimation

        total_views = c["total_views"]
        monthly_views = (total_views / active_days) * 30 #roughly a month

        # Apply different CPM based on content type
        cpm = shortsCPM if c["makes_shorts"] else longformCPM
        monthly_revenue = (monthly_views / 1000) * cpm

        #append calculated values to channel dict
        c["monthly_revenue"] = round(monthly_revenue, 2)
        c["age_days"] = age_days
        c["active_days_used"] = active_days
        c["cpm_used"] = cpm
        revenueList.append(c)

    print("Calculated estimated revenue for ",{len(revenueList)}," channels.")
    return revenueList


def build_csv(data, keyword):
    if data == None or len(data) == 0:
        print("No data to save.")
        return

    #Use pandas to build and save CSV
    df = pd.DataFrame(data)
    filename = os.path.join('channels', f"{keyword}_channel_revenue.csv")
    df = df[[
        "channel_name",
        "channel_id",
        "channel_creation_date",
        "makes_shorts",
        "cpm_used",
        "monthly_revenue"
    ]]
    df.to_csv(filename, index=False)
    print("Saved",len(df)," rows to ",filename)
    print(df.head())


# Execution
if __name__ == "__main__":
    keyword = input("Enter keyword to search for videos: ")
    max_results = int(input("Enter maximum number of videos to scrape (1–50): "))

    channels = search_videos(keyword, max_results)
    stats = channel_stats(channels)
    revenueList = monthly_estimate(stats)
    build_csv(revenueList, keyword)
