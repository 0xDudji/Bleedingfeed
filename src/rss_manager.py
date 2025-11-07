import feedparser
import json
from utils import read_json_file, write_json_file, reset_json_file

import os
rss_feeds_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "rss_feeds.json")
processed_articles_file = "processed_articles.json"

def get_feeds():
    data = read_json_file(rss_feeds_file)
    return data.get("feeds", [])

def fetch_new_articles(feed_url):
    feed = feedparser.parse(feed_url)
    processed_articles = read_json_file(processed_articles_file)
    new_articles = []
    for entry in feed.entries[:60]:
        if entry.id not in processed_articles:  
            new_articles.append(entry)
            processed_articles[entry.id] = {
                "title": entry.title,
                "link": entry.link,
            }
        elif len(processed_articles) >= 100:
            # If we have 100 processed articles, reset the file to avoid bloat
            reset_json_file(processed_articles_file)
            continue
        else:
            continue

    write_json_file(processed_articles_file, processed_articles)
    print(f"Fetched {len(new_articles)} new articles from {feed_url}")
    return new_articles
