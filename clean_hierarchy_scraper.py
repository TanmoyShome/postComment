#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Facebook Comment Scraper with Clean Hierarchy Building
Uses visual structure and ordering to determine parent-child relationships
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import time
import json
import re
from datetime import datetime
from dotenv import load_dotenv
import os
load_dotenv()

EMAIL = os.getenv("EMAIL")
PASSWORD = os.getenv("PASSWORD")
POST_URL = os.getenv("POST_URL")

def setup_driver():
    options = webdriver.ChromeOptions()
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_argument('--start-maximized')
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_cdp_cmd('Network.setUserAgentOverride', {
        "userAgent": 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    })
    return driver

def login_to_facebook(driver, email, password):
    print("Logging in to Facebook...")
    driver.get("https://www.facebook.com/")
    time.sleep(4)
    
    try:
        email_field = driver.find_element(By.CSS_SELECTOR, "input[name='email']")
        email_field.send_keys(email)
        time.sleep(1)
        
        password_field = driver.find_element(By.CSS_SELECTOR, "input[name='pass']")
        password_field.send_keys(password)
        time.sleep(1)
        
        login_button = driver.find_element(By.CSS_SELECTOR, "button[name='login']")
        login_button.click()
        time.sleep(6)
        
        print("Login successful!")
        return True
    except Exception as e:
        print(f"Login error: {str(e)}")
        return False

def scroll_to_load_content(driver):
    print("Scrolling to load all comments...")
    last_height = driver.execute_script("return document.body.scrollHeight")
    no_change_count = 0
    scroll_count = 0
    
    while no_change_count < 5 and scroll_count < 30:  # Stop after 5 identical heights or 30 scrolls
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(3)
        scroll_count += 1
        
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            no_change_count += 1
        else:
            no_change_count = 0
            print(f"  Loaded more content (scroll {scroll_count})...")
        last_height = new_height
    
    print(f"Finished scrolling after {scroll_count} scrolls")
    driver.execute_script("window.scrollTo(0, 0);")
    time.sleep(3)

def expand_all_reply_buttons(driver):
    """Click all 'View replies' buttons to expand nested comments"""
    print("\nExpanding all replies...")
    
    total_expanded = 0
    no_button_rounds = 0
    
    for round_num in range(30):  # More rounds
        try:
            # Scroll a bit to trigger lazy loading
            if round_num > 0:
                driver.execute_script("window.scrollBy(0, 500);")
                time.sleep(1)
            
            # Find all elements that might be reply expansion buttons
            buttons = driver.find_elements(By.XPATH, "//span[contains(text(), 'reply') or contains(text(), 'replies')]")
            
            if not buttons:
                no_button_rounds += 1
                if no_button_rounds >= 3:  # Stop after 3 consecutive rounds with no buttons
                    print(f"Round {round_num + 1}: No buttons for 3 rounds, stopping")
                    break
                print(f"Round {round_num + 1}: No buttons found, continuing...")
                continue
            else:
                no_button_rounds = 0  # Reset counter
            
            clicked_this_round = 0
            for button in buttons[:10]:  # Process more buttons per round
                try:
                    # Try to find clickable parent
                    clickable = button
                    try:
                        clickable = button.find_element(By.XPATH, "./ancestor::div[@role='button'][1]")
                    except:
                        pass
                    
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", clickable)
                    time.sleep(0.3)
                    
                    try:
                        clickable.click()
                    except:
                        driver.execute_script("arguments[0].click();", clickable)
                    
                    clicked_this_round += 1
                    time.sleep(1.5)  # Wait for replies to load
                except:
                    continue
            
            if clicked_this_round > 0:
                print(f"Round {round_num + 1}: Expanded {clicked_this_round} reply threads")
                total_expanded += clicked_this_round
            
        except Exception as e:
            print(f"Round {round_num + 1} error: {e}")
            continue
    
    print(f"Total expansions: {total_expanded}")
    return total_expanded

def extract_comments_with_hierarchy(driver):
    """Extract comments and build hierarchy based on visual structure"""
    print("\nExtracting comments...")
    
    # DEBUG: Save page source
    with open('page_after_expansion.html', 'w', encoding='utf-8') as f:
        f.write(driver.page_source)
    print("Saved page source to page_after_expansion.html")
    
    # Get all comment elements
    comment_elements = driver.find_elements(By.CSS_SELECTOR, "div[aria-label*='Comment by']")
    print(f"Found {len(comment_elements)} comment elements with 'Comment by' selector")
    
    # Try alternative selectors
    alt_elements = driver.find_elements(By.CSS_SELECTOR, "div[aria-label*='eply by']")  # "Reply by" without R
    print(f"Found {len(alt_elements)} with 'eply by' selector")
    
    # Get all aria-labels and filter - but handle stale elements
    all_aria_labels = driver.find_elements(By.CSS_SELECTOR, "div[aria-label]")
    comment_like = []
    for e in all_aria_labels:
        try:
            label = e.get_attribute('aria-label')
            if label and ('comment' in label.lower() or 'reply' in label.lower() or 'epl' in label.lower()):
                comment_like.append(e)
        except:
            continue  # Skip stale elements
    
    print(f"Found {len(comment_like)} elements with comment/reply/epl in aria-label")
    
    if comment_like:
        print(f"Sample aria-labels:")
        for elem in comment_like[:5]:
            print(f"  - {elem.get_attribute('aria-label')[:100]}")
    
    # Use the best match
    comment_elements = comment_like if len(comment_like) > len(comment_elements) else comment_elements
    
    if not comment_elements:
        return []
    
    # Extract data for each comment with position info
    all_comments = []
    for idx, elem in enumerate(comment_elements):
        try:
            aria_label = elem.get_attribute("aria-label") or ""
            
            # Extract author
            author = "Unknown"
            # Try "Comment by" first
            match = re.search(r'Comment by ([^,.:]+)', aria_label)
            if match:
                author = match.group(1).strip()
            else:
                # Try "Reply by"
                match = re.search(r'Reply by ([^,.:]+)', aria_label)
                if match:
                    author = match.group(1).strip()
                else:
                    # Try Bengali/other patterns
                    match = re.search(r'(?:eply by|মন্তব্য|রিপ্লাই)\s+([^,.:]+)', aria_label)
                    if match:
                        author = match.group(1).strip()
            
            # Extract text
            text = ""
            try:
                text_divs = elem.find_elements(By.CSS_SELECTOR, "div[dir='auto']")
                for div in text_divs:
                    div_text = div.text.strip()
                    if div_text and len(div_text) > len(text):
                        text = div_text
            except:
                text = elem.text.strip()
            
            if text.startswith(author):
                text = text[len(author):].strip()
            
            # Get timestamp
            timestamp = ""
            try:
                time_links = elem.find_elements(By.CSS_SELECTOR, "a")
                for link in time_links:
                    link_text = link.text.strip()
                    if any(kw in link_text.lower() for kw in ['week', 'day', 'hour', 'min', 'sec', 'ago', 'য়', 'সপ্তাহ']):
                        timestamp = link_text
                        break
            except:
                pass
            
            # Get position
            location = elem.location
            x_pos = location['x']
            y_pos = location['y']
            
            all_comments.append({
                "id": idx + 1,
                "author": author,
                "text": text,
                "timestamp": timestamp,
                "x_pos": x_pos,
                "y_pos": y_pos,
                "replies": []
            })
            
        except Exception as e:
            continue
    
    # Sort by y position (top to bottom)
    all_comments.sort(key=lambda c: c['y_pos'])
    
    # Assign new sequential IDs
    for idx, comment in enumerate(all_comments):
        comment['id'] = idx + 1
    
    # Find unique x positions to determine depth levels
    x_positions = sorted(set(c['x_pos'] for c in all_comments))
    print(f"Found {len(x_positions)} unique x-positions: {x_positions[:5]}...")
    
    # Assign depth based on x position
    def get_depth(x_pos):
        try:
            return x_positions.index(x_pos)
        except:
            return 0
    
    for comment in all_comments:
        comment['depth'] = get_depth(comment['x_pos'])
    
    # Build hierarchy: each comment's parent is the most recent comment with lower depth
    for i in range(len(all_comments)):
        current = all_comments[i]
        current_depth = current['depth']
        
        # Look backwards to find parent
        for j in range(i - 1, -1, -1):
            if all_comments[j]['depth'] < current_depth:
                current['parent_id'] = all_comments[j]['id']
                break
    
    # Build tree structure
    def build_tree(comments):
        # Create lookup
        by_id = {c['id']: c.copy() for c in comments}
        for c in by_id.values():
            c['replies'] = []
        
        # Build parent-child relationships
        root_comments = []
        for comment in by_id.values():
            parent_id = comment.get('parent_id')
            if parent_id and parent_id in by_id:
                by_id[parent_id]['replies'].append(comment)
            else:
                root_comments.append(comment)
        
        # Clean up temp fields
        def clean(node):
            node.pop('x_pos', None)
            node.pop('y_pos', None)
            node.pop('depth', None)
            node.pop('parent_id', None)
            for child in node.get('replies', []):
                clean(child)
        
        for c in root_comments:
            clean(c)
        
        return root_comments
    
    tree = build_tree(all_comments)
    
    # Count total
    def count_total(comments):
        total = len(comments)
        for c in comments:
            total += count_total(c.get('replies', []))
        return total
    
    total = count_total(tree)
    print(f"✓ Extracted {len(tree)} top-level comments, {total} total")
    
    return tree

def extract_post_text(driver):
    try:
        for selector in ["div[data-ad-preview='message']", "div[dir='auto'][style*='text-align']"]:
            try:
                elem = driver.find_element(By.CSS_SELECTOR, selector)
                text = elem.text.strip()
                if text and len(text) > 5:
                    return text
            except:
                continue
        return "Could not extract post text"
    except:
        return "Error extracting post"

def main():
    driver = None
    try:
        driver = setup_driver()
        
        if not login_to_facebook(driver, EMAIL, PASSWORD):
            return
        
        print(f"\nNavigating to post...")
        driver.get(POST_URL)
        time.sleep(5)
        
        post_text = extract_post_text(driver)
        print(f"POST TEXT: {post_text}")
        
        scroll_to_load_content(driver)
        
        # Expand all replies
        expand_all_reply_buttons(driver)
        
        # Scroll again after expansions to load any newly revealed content
        print("\nScrolling again after expansions...")
        for i in range(5):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
        driver.execute_script("window.scrollTo(0, 0);")
        
        # Wait for DOM to settle after all expansions
        time.sleep(5)
        
        # Extract with hierarchy
        comments = extract_comments_with_hierarchy(driver)
        
        # Save
        data = {
            "post_url": POST_URL,
            "post_text": post_text,
            "scraped_at": datetime.now().isoformat(),
            "total_top_level_comments": len(comments),
            "comments": comments
        }
        
        output_file = "facebook_clean_hierarchy.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"\n✓ Data saved to '{output_file}'")
        
        # Print tree
        def print_tree(comments_list, indent=0):
            for c in comments_list:
                prefix = "  " * indent + ("  └─ " if indent > 0 else "├─ ")
                print(f"{prefix}[{c['id']}] {c['author']}: {c['text'][:40]}...")
                if c.get('replies'):
                    print_tree(c['replies'], indent + 1)
        
        print("\n=== Comment Tree ===")
        print_tree(comments[:3])  # Show first 3 for brevity
        
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        if driver:
            print("\nClosing browser...")
            time.sleep(3)
            driver.quit()

if __name__ == "__main__":
    main()
