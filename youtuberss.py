# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "google-api-python-client>=2.187.0",
#     "google-auth-httplib2>=0.3.0",
#     "google-auth-oauthlib>=1.2.3",
# ]
# ///

import os
import xml.etree.ElementTree as ET
from xml.dom import minidom

import google_auth_oauthlib.flow
import googleapiclient.discovery
import googleapiclient.errors

SCOPES = ["https://www.googleapis.com/auth/youtube.readonly"]


def get_authenticated_service():
    flow = google_auth_oauthlib.flow.InstalledAppFlow.from_client_secrets_file(
        "client_secret.json",  # oauth client credentials
        SCOPES,
    )
    credentials = flow.run_local_server(port=0)
    return googleapiclient.discovery.build(
        "youtube",
        "v3",
        credentials=credentials,
    )


def get_subscriptions(youtube) -> dict:
    subscriptions = []
    request = youtube.subscriptions().list(
        part="snippet",
        mine=True,
        maxResults=50,
    )
    while request:
        response = request.execute()
        for item in response.get("items", []):
            title = item["snippet"]["title"]
            channel_id = item["snippet"]["resourceId"]["channelId"]
            subscriptions.append({"title": title, "id": channel_id})
        # check for more pages
        request = youtube.subscriptions().list_next(request, response)
    return subscriptions


def _to_opml(subscriptions):
    """quick and dirty opml output"""
    with open("subscriptions.opml", "w") as f:
        head = """<?xml version="1.0" encoding="UTF-8"?>
            <opml version="2.0">
            <head>
            <title>
                Subscriptions
            </title>
            </head>
            <body>
            <outline text="Youtube Subscriptions" title="Youtube Subscriptions">
        """
        tail = """</outline></body></opml>"""
        f.write(head)
        for sub in subscriptions:
            entry = f"""<outline text="{sub['title']}" title="{sub['title']}" xmlUrl="https://www.youtube.com/feeds/videos.xml?channel_id={sub['id']}"/>\n"""
            f.write(entry)
        f.write(tail)


def to_opml(subscriptions):
    # head
    root = ET.Element("opml", version="2.0")
    head = ET.SubElement(root, "head")
    title_element = ET.SubElement(head, "title")
    title_element.text = "Subscriptions"
    body = ET.SubElement(root, "body")
    parent_outline = ET.SubElement(
        body,
        "outline",
        text="Youtube Subscriptions",
        title="Youtube Subscriptions",
    )

    # feeds
    for sub in subscriptions:
        xml_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={sub['id']}"
        ET.SubElement(
            parent_outline,
            "outline",
            type="rss",
            text=sub["title"],
            title=sub["title"],
            xmlUrl=xml_url,
        )

    xml_str = ET.tostring(root, encoding="utf-8")
    pretty = minidom.parseString(xml_str).toprettyxml(indent="  ", encoding="UTF-8")
    with open("subscriptions.opml", "wb") as f:
        f.write(pretty)


def main():
    os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

    try:
        youtube = get_authenticated_service()
        subs = get_subscriptions(youtube)
        print(f"Total Subscriptions Found: {len(subs)}\n")
        for sub in subs:
            print(f"- {sub['title']} (ID: {sub['id']})")
    except googleapiclient.errors.HttpError as e:
        print(f"An HTTP error occurred: {e}")
    to_opml(subs)


if __name__ == "__main__":
    main()
