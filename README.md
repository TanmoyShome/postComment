# Facebook Comments Scraper

## Problem: user_posts Permission Not Available

The `user_posts` permission requires Facebook App Review, which is not granted for development apps. Here are your options:

## Solution 1: Use Facebook Page (RECOMMENDED ✅)

Facebook Pages have full API access without special permissions!

### Steps:
1. Create a Facebook Page: https://www.facebook.com/pages/create
2. Share/repost your content to that Page
3. Get Page Access Token:
   - Go to: https://developers.facebook.com/tools/explorer/
   - Select your Page from dropdown (top right)
   - Generate Access Token
4. Get Page ID and Post ID:
   - Go to your page post
   - Click timestamp
   - URL will be: `/PAGE_NAME/posts/POST_ID`
5. Update `.env`:
   ```
   POST_ID=PAGE_ID_POST_ID
   ACCESS_TOKEN=your_page_access_token
   ```

## Solution 2: Find Numeric Post ID

### Steps:
1. Run the helper script:
   ```bash
   python get_post_id.py
   ```

2. Follow the instructions to get your numeric post ID

3. Update `.env`:
   ```
   POST_ID=YOUR_USER_ID_POST_NUMBER
   ACCESS_TOKEN=your_token
   ```

## Solution 3: Use Public Posts Only

If the post is public, you might be able to access it through the post's permalink, but this is very limited.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
timeout 600 python clean_hierarchy_scraper.py 2>&1 | tail -60
```