from brain import generate_post_idea
from visual import create_carousel
from reel_maker import create_reel
from publisher import publish_carousel, publish_reel
import sys

def run_pipeline(force_format=None, use_trending=True):
    print("\n🤖 Pipeline started...")
    try:
        print("🧠 Generating post idea...")
        post = generate_post_idea(use_trending=use_trending)

        if force_format:
            post["format"] = force_format
            print(f"   ⚡ Format forced to: {force_format}")

        print(f"   Topic: {post['topic']} | Format: {post['format']}")
        print(f"   Hook: {post['hook']}")

        alt_text = post.get("alt_text")
        if post["format"] == "reel":
            print("🎬 Creating Reel...")
            video_path = create_reel(post["slides"], post["topic"])
            print("🚀 Publishing Reel...")
            publish_reel(video_path, post["caption"], post["hashtags"], alt_text=alt_text)
        else:
            print("🎨 Building carousel...")
            image_paths = create_carousel(post["slides"], post["topic"])
            print("🚀 Publishing Carousel...")
            publish_carousel(image_paths, post["caption"], post["hashtags"], alt_text=alt_text)

    except Exception as e:
        print(f"❌ Pipeline failed: {e}")

if __name__ == "__main__":
    fmt = None
    use_trending = True
    
    if "--format" in sys.argv:
        idx = sys.argv.index("--format")
        if idx + 1 < len(sys.argv):
            fmt = sys.argv[idx + 1]
            
    if "--no-trending" in sys.argv:
        use_trending = False

    run_pipeline(force_format=fmt, use_trending=use_trending)