# import cloudinary
# import cloudinary.uploader
# import requests
# from config import (
#     INSTAGRAM_ACCOUNT_ID, INSTAGRAM_ACCESS_TOKEN,
#     CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET,
#     DRY_RUN
# )

# # Configure Cloudinary if credentials exist
# if CLOUDINARY_CLOUD_NAME and CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET:
#     cloudinary.config(
#         cloud_name=CLOUDINARY_CLOUD_NAME,
#         api_key=CLOUDINARY_API_KEY,
#         api_secret=CLOUDINARY_API_SECRET
#     )
#     cloudinary_configured = True
# else:
#     cloudinary_configured = False

# BASE_URL = "https://graph.facebook.com/v19.0"

# def upload_image(path: str) -> str:
#     """Upload image to Cloudinary, return public URL (or local path if dry run/no credentials)"""
#     if DRY_RUN and not (CLOUDINARY_CLOUD_NAME and CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET):
#         print(f"  [DRY RUN] Cloudinary credentials missing, using local path: {path}")
#         return f"file://{path}"
    
#     result = cloudinary.uploader.upload(path, folder="matterofai")
#     return result["secure_url"]

# def create_media_container(image_url: str, is_carousel_item=True) -> str:
#     """Register image with Instagram, return container ID"""
#     if DRY_RUN:
#         import uuid
#         mock_id = f"mock_container_{uuid.uuid4().hex[:8]}"
#         print(f"  [DRY RUN] Registered container for {image_url} -> ID: {mock_id}")
#         return mock_id

#     res = requests.post(
#         f"{BASE_URL}/{INSTAGRAM_ACCOUNT_ID}/media",
#         params={
#             "image_url": image_url,
#             "is_carousel_item": is_carousel_item,
#             "access_token": INSTAGRAM_ACCESS_TOKEN
#         }
#     )
#     res.raise_for_status()
#     return res.json()["id"]

# def publish_carousel(image_paths: list, caption: str, hashtags: list) -> bool:
#     """Full pipeline: upload → containerize → publish"""
    
#     if DRY_RUN:
#         print("\n🚧 --- DRY RUN ACTIVE (Bypassing Instagram API) ---")
    
#     print("📤 Uploading images...")
#     urls = [upload_image(p) for p in image_paths]

#     print("📦 Creating Instagram media containers...")
#     container_ids = [create_media_container(url) for url in urls]

#     print("🎠 Creating carousel container...")
#     full_caption = f"{caption}\n\n{' '.join(['#' + h for h in hashtags])}"
    
#     if DRY_RUN:
#         print("🚀 [DRY RUN] Publishing carousel to Instagram...")
#         print(f"  Caption:\n  {'-'*40}\n  {full_caption}\n  {'-'*40}")
#         print(f"  Carousel items (URLs): {urls}")
#         print("✅ [DRY RUN] Post simulated successfully!")
#         return True

#     carousel_res = requests.post(
#         f"{BASE_URL}/{INSTAGRAM_ACCOUNT_ID}/media",
#         params={
#             "media_type": "CAROUSEL",
#             "children": ",".join(container_ids),
#             "caption": full_caption,
#             "access_token": INSTAGRAM_ACCESS_TOKEN
#         }
#     )
#     carousel_res.raise_for_status()
#     carousel_id = carousel_res.json()["id"]

#     print("🚀 Publishing to Instagram...")
#     publish_res = requests.post(
#         f"{BASE_URL}/{INSTAGRAM_ACCOUNT_ID}/media_publish",
#         params={
#             "creation_id": carousel_id,
#             "access_token": INSTAGRAM_ACCESS_TOKEN
#         }
#     )
#     publish_res.raise_for_status()
#     print("✅ Post published successfully!")
#     return True



import sys
import moviepy
from moviepy.video.io.VideoFileClip import VideoFileClip
from moviepy.audio.io.AudioFileClip import AudioFileClip
moviepy.VideoFileClip = VideoFileClip
moviepy.AudioFileClip = AudioFileClip
sys.modules['moviepy'].VideoFileClip = VideoFileClip
sys.modules['moviepy'].AudioFileClip = AudioFileClip

from instagrapi import Client
from instagrapi.exceptions import LoginRequired
import os
import json
from dotenv import load_dotenv

load_dotenv()

SESSION_FILE = "session.json"

def get_client() -> Client:
    cl = Client()
    
    # Reuse session if exists (avoids repeated logins)
    if os.path.exists(SESSION_FILE):
        try:
            cl.load_settings(SESSION_FILE)
            cl.login(
                os.getenv("INSTAGRAM_USERNAME"),
                os.getenv("INSTAGRAM_PASSWORD")
            )
            cl.get_timeline_feed()  # test if session valid
            print("✅ Reused existing session")
            return cl
        except LoginRequired:
            print("⚠️  Session expired, logging in fresh...")
    
    # Fresh login
    cl.login(
        os.getenv("INSTAGRAM_USERNAME"),
        os.getenv("INSTAGRAM_PASSWORD")
    )
    cl.dump_settings(SESSION_FILE)
    print("✅ Logged in fresh, session saved")
    return cl

def publish_carousel(image_paths: list, caption: str, hashtags: list, alt_text: str = None) -> bool:
    try:
        cl = get_client()
        
        full_caption = f"{caption}\n\n{' '.join(['#' + h for h in hashtags])}"
        
        # instagrapi needs PIL paths as Path objects
        from pathlib import Path
        paths = [Path(p) for p in image_paths]
        
        extra_data = {}
        if alt_text:
            extra_data["custom_accessibility_caption"] = alt_text
        
        if len(paths) == 1:
            # Single image post
            cl.photo_upload(paths[0], full_caption, extra_data=extra_data)
        else:
            # Carousel post
            cl.album_upload(paths, full_caption, extra_data=extra_data)
        
        print("✅ Posted to Instagram successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Publishing failed: {e}")
        return False

def publish_reel(video_path: str, caption: str, hashtags: list, alt_text: str = None) -> bool:
    """Publishes a vertical video as an Instagram Reel"""
    try:
        cl = get_client()
        full_caption = f"{caption}\n\n{' '.join(['#' + h for h in hashtags])}"
        
        from pathlib import Path
        extra_data = {}
        if alt_text:
            extra_data["custom_accessibility_caption"] = alt_text
            
        cl.clip_upload(Path(video_path), full_caption, extra_data=extra_data)
        
        print("✅ Reel published successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Reel publishing failed: {e}")
        return False

# Quick test
if __name__ == "__main__":
    test_paths = ["queue/test_slide_1.png", "queue/test_slide_2.png"]
    test_caption = "This is a test post from our autonomous pipeline."
    test_tags = ["AI", "MachineLearning", "LearnAI"]
    publish_carousel(test_paths, test_caption, test_tags)