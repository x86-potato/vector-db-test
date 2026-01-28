import os
from youtube_transcript_api import YouTubeTranscriptApi
import config as config



OUTPUT_DIR = "transcripts"  # folder to store transcripts

def save_transcript(video_id: str, out_dir: str):
    #check if transcript already exists
    out_path = os.path.join(out_dir, f"{video_id}.txt")
    if os.path.exists(out_path):
        print(f"Transcript for {video_id} already exists, skipping download.")
        return
    try:
        api = YouTubeTranscriptApi()
        transcript = api.fetch(video_id)
    except Exception as e:
        print(f"Skipping {video_id}: {e}")
        return

    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{video_id}.txt")
    with open(out_path, "w", encoding="utf-8") as f:
        for snippet in transcript:
            f.write(snippet.text + "\n")
    print(f"Saved {out_path}")

if __name__ == "__main__":
    for vid in config.VIDEO_IDS:
        save_transcript(vid, OUTPUT_DIR)
