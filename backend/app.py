import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv
from analysis import analyze_song
import yt_dlp

load_dotenv()

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "..", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

LAST_ANALYSIS = {}

@app.route("/upload", methods=["POST"])
def upload_song():
    global LAST_ANALYSIS

    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    save_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(save_path)

    analysis = analyze_song(save_path, hint=file.filename)
    LAST_ANALYSIS = analysis

    # build a URL so the frontend can play the file
    file_url = request.host_url.rstrip("/") + "/uploads/" + file.filename

    return jsonify({
        "message": "File uploaded and analyzed",
        "analysis": analysis,
        "file_url": file_url,
    })

"""
Chat functionality has been removed; the frontend no longer uses this endpoint.
"""


@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    # serve saved files so they can be played in the browser
    return send_from_directory(UPLOAD_FOLDER, filename)


@app.route("/analyze_youtube", methods=["POST"])
def analyze_youtube():
    data = request.get_json() or {}
    url = data.get("url", "").strip()
    if not url:
        return jsonify({"error": "No URL provided"}), 400

    # ensure ffmpeg/ffprobe are available before calling yt-dlp
    import shutil
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        return jsonify({
            "error": (
                "ffmpeg and/or ffprobe not found. "
                "Install FFmpeg (https://ffmpeg.org/download.html) and make sure the binaries are on your PATH, "
                "or set 'ffmpeg_location' in the ydl_opts configuration."
            )
        }), 500

    # download audio from YouTube and convert to mp3
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(UPLOAD_FOLDER, '%(id)s.%(ext)s'),
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'noplaylist': True,
        'quiet': True,
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
        filename = f"{info['id']}.mp3"
        filepath = os.path.join(UPLOAD_FOLDER, filename)
    except Exception as e:
        return jsonify({"error": f"YouTube download failed: {e}"}), 500

    analysis = analyze_song(filepath, hint=url)
    global LAST_ANALYSIS
    LAST_ANALYSIS = analysis
    file_url = request.host_url.rstrip("/") + "/uploads/" + filename
    
    # Return normalized filename for frontend
    analysis["filename"] = f"YouTube: {info.get('title', 'Stream')}"
    
    return jsonify({"analysis": analysis, "file_url": file_url})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
