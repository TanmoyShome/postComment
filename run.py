import requests
import os
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

USER_ID = os.getenv('USER_ID')  # e.g., 1332280141918265
POST_SUFFIX = os.getenv('POST_SUFFIX')  # e.g., 1329449195534693
ACCESS_TOKEN = os.getenv('ACCESS_TOKEN')
API_VERSION = "v24.0"

def build_object_id(user_id, post_suffix):
    return f"{user_id}_{post_suffix}"

object_id = build_object_id(USER_ID, POST_SUFFIX)
print(f"Debug: Object ID = {object_id}")

# Test post access
meta_url = f"https://graph.facebook.com/{API_VERSION}/{object_id}?fields=id,message,privacy&access_token={ACCESS_TOKEN}"
meta_resp = requests.get(meta_url).json()
print(f"Debug: Post meta response = {meta_resp}")
if 'error' in meta_resp:
    print("Graph API error (post lookup):", meta_resp['error']['message'])
    raise SystemExit(1)
if meta_resp.get('privacy', {}).get('value') != 'EVERYONE':
    print("Warning: Post privacy is not public—set to Public on Facebook.")

# Fetch comments with recursion for replies
def fetch_comments(url, all_comments=[], parent_id=''):
    print(f"Debug: Fetching from URL: {url}")
    while url:
        resp = requests.get(url)
        data = resp.json()
        print(f"Debug: Raw response = {data}")  # Full debug
        if 'error' in data:
            print("Graph API error (comments):", data['error']['message'])
            raise SystemExit(1)
        page_comments = data.get('data', [])
        print(f"Debug: Found {len(page_comments)} comments in this page")
        for comment in page_comments:
            comment_data = {
                'parent_id': parent_id,
                'comment_id': comment.get('id', ''),
                'name': (comment.get('from') or {}).get('name', ''),
                'message': comment.get('message', ''),
                'time': comment.get('created_time', '')
            }
            all_comments.append(comment_data)
            # Recurse for replies — escape {name} → {{name}}
            replies_url = f"https://graph.facebook.com/{API_VERSION}/{comment['id']}/comments?fields=from{{name}},message,created_time&limit=100&access_token={ACCESS_TOKEN}"
            fetch_comments(replies_url, all_comments, comment['id'])
        url = data.get('paging', {}).get('next')
    return all_comments

# Fixed: Escape {name} → {{name}}
base_url = f"https://graph.facebook.com/{API_VERSION}/{object_id}/comments?fields=from{{name}},message,created_time&limit=100&access_token={ACCESS_TOKEN}"
all_comments = fetch_comments(base_url)

print(f"Debug: Total comments/replies fetched: {len(all_comments)}")
if not all_comments:
    print("No comments found. But post exists and is public.")
    print("→ Possible reasons:")
    print("   1. No one has commented yet.")
    print("   2. Comments are hidden or from blocked users.")
    print("   3. Try commenting yourself to test.")
    raise SystemExit(0)

df = pd.DataFrame(all_comments)
df.to_excel('comments_and_replies.xlsx', index=False)
print(f"Saved {len(all_comments)} comments and replies to comments_and_replies.xlsx")