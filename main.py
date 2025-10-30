import os
from key import key
from googleapiclient.discovery import build

api_key = key

youtube = build("youtube", "v3", developerKey=api_key)

#Function to search for channels related to a keyword

def search_channels(keyword, max_results=5):



    channelList = youtube.search().list(
        part="snippet",
        q=keyword,
        type="channel",
        maxResults=max_results,
        pageToken=None
    ).execute()

    # Build list of dicts {channelId: channelName}
    channel_data = []

    for i, item in enumerate(channelList["items"]):
        channel_id = item["id"]["channelId"]
        channel_name = item["snippet"]["title"]

        # Store as a proper dict with clear field names
        channel_data.append({
            "index": i,
            "channel_id": channel_id,
            "channel_name": channel_name
        })

    # Print them all
    for entry in channel_data:
        print("Index:", entry["index"])
        print("Channel ID:", entry["channel_id"])
        print("Channel Name:", entry["channel_name"])

        print("---")
    
x = search_channels("programming tutorials", max_results=10)