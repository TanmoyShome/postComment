import requests
import os
import pandas as pd
import json
from dotenv import load_dotenv

load_dotenv()

POST_ID=os.getenv('POST_ID')
PAGE_ID=os.getenv('PAGE_ID')
ACCESS_TOKEN=os.getenv('ACCESS_TOKEN')

API_VERSION = "v24.0"

def build_object_id(page_id, post_id):
    # Using only POST_ID causes (#12). Use PAGE_ID_POST_ID for page posts.
    return post_id if '_' in post_id else f"{page_id}_{post_id}"

object_id = build_object_id(PAGE_ID, POST_ID)

# Validate the object id first to surface clear errors early
meta_url = f"https://graph.facebook.com/{API_VERSION}/{object_id}?fields=id,permalink_url&access_token={ACCESS_TOKEN}"
meta_resp = requests.get(meta_url).json()
if 'error' in meta_resp:
    print("Graph API error (object lookup):", meta_resp['error']['message'])
    print("Hint: Ensure this is a PAGE post and the token is a Page Access Token with pages_read_engagement.")
    raise SystemExit(1)

# Fetch comments with pagination
url = f"https://graph.facebook.com/{API_VERSION}/{object_id}/comments?fields=from,name,message,created_time&limit=100&access_token={ACCESS_TOKEN}"
all_comments = []

while url:
    resp = requests.get(url)
    data = resp.json()
    if 'error' in data:
        print("Graph API error (comments):", data['error']['message'])
        print("Hint: Check token validity/permissions and that the post is on a Page.")
        raise SystemExit(1)
    page_comments = data.get('data', [])
    all_comments.extend(page_comments)
    url = data.get('paging', {}).get('next')

if not all_comments:
    print("No comments found or not accessible.")
    raise SystemExit(0)

def get_comments(comment):
    return {
        'name': (comment.get('from') or {}).get('name', ''),
        'message': comment.get('message', ''),
        'time': comment.get('created_time', '')
    }

excel_data = [get_comments(c) for c in all_comments]
df = pd.DataFrame(excel_data)
df.to_excel('comments.xlsx', index=False)
print(f"Saved {len(excel_data)} comments to comments.xlsx")
