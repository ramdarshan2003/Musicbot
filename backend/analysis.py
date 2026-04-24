import os
import json
import librosa
import numpy as np
from collections import Counter
import requests
import google.generativeai as genai
from hf_client import get_hf_metrics

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# Build major/minor triad templates for all keys
def generate_chord_templates():
    templates = {}
    major_shape = np.array([1,0,0,0,1,0,0,1,0,0,0,0])  # 1,3,5
    minor_shape = np.array([1,0,0,1,0,0,0,1,0,0,0,0])  # 1,b3,5

    for i, note in enumerate(NOTE_NAMES):
        templates[note] = np.roll(major_shape, i)
        templates[note + "m"] = np.roll(minor_shape, i)

    return templates

CHORD_TEMPLATES = generate_chord_templates()

def detect_key(chroma_mean):
    major_profile = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    minor_profile = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])

    best_score = -1
    best_key = 0
    best_mode = "major"

    for i in range(12):
        score_major = np.dot(np.roll(chroma_mean, -i), major_profile)
        score_minor = np.dot(np.roll(chroma_mean, -i), minor_profile)

        if score_major > best_score:
            best_score = score_major
            best_key = i
            best_mode = "major"
        if score_minor > best_score:
            best_score = score_minor
            best_key = i
            best_mode = "minor"

    key_name = NOTE_NAMES[best_key]
    scale_name = "Major" if best_mode == "major" else "Minor"
    return key_name, scale_name

def best_chord_for_chroma(chroma_vec):
    best_chord = None
    best_score = -1
    for chord, template in CHORD_TEMPLATES.items():
        score = np.dot(chroma_vec, template)
        if score > best_score:
            best_score = score
            best_chord = chord
    return best_chord

def smooth_chords(chords, min_len=4):
    """
    Remove very short chord blips.
    Keep a chord only if it lasts at least min_len frames.
    """
    if not chords:
        return []

    smoothed = []
    current = chords[0]
    count = 1

    for ch in chords[1:]:
        if ch == current:
            count += 1
        else:
            if count >= min_len:
                smoothed.extend([current] * count)
            # else: drop short blip
            current = ch
            count = 1

    if count >= min_len:
        smoothed.extend([current] * count)

    return smoothed

def compress_progression(chords):
    """Compress repeating chords into a clean progression"""
    progression = []
    last = None
    for ch in chords:
        if ch != last:
            progression.append(ch)
            last = ch
    return progression

def guess_mood(bpm, scale):
    if bpm is None:
        return "Unknown Mood"
    if scale == "Major":
        return "Energetic / Happy" if bpm > 120 else "Happy / Calm"
    else:
        return "Sad / Emotional" if bpm < 90 else "Dark / Intense"

def call_gemini_intelligence(metrics):
    """
    Uses Gemini to provide expert musicological insights based on extracted features.
    """
    api_key = os.getenv("GOOGLE_API_KEY")
    key_val = metrics.get("key") or "C Major"
    if not api_key or "your_gemini_api_key_here" in api_key:
        return {
            "mood": guess_mood(metrics.get("tempo", 0), key_val.split()[-1]),
            "raga": metrics.get("raga") or "Unknown",
            "insight": "Gemini API key not configured for deep analysis."
        }

    try:
        genai.configure(api_key=api_key)
        # Use gemini-flash-latest as observed in list_models
        model = genai.GenerativeModel("gemini-flash-latest")
        
        prompt = f"""
        You are an expert musicologist. Analyze the following musical features extracted from a song:
        - Tempo (BPM): {metrics.get('tempo')}
        - Key: {metrics.get('key')}
        - Chords: {metrics.get('chords')}
        - Genre: {metrics.get('genre')}
        - Detected Raga: {metrics.get('raga')}
        - Notes Used: {metrics.get('notes')}

        Task:
        1. Identify the most likely Mood of the song (be specific and nuanced, e.g., 'Uplifting & Jubilant', 'Melancholic/Soulful').
        2. Identify the correct Musical Key (e.g., 'C Major', 'F# Minor'). Use the provided chords and notes as strong evidence.
        3. Verify or identify the Raga (Indian Classical). If the 'Detected Raga' is provided, validate it or suggest a better one.
        4. Provide a one-sentence 'Expert Insight' about the style or composition.

        Return ONLY a JSON object with keys: "mood", "key", "raga", "insight".
        """
        
        response = model.generate_content(prompt)
        # Handle cases where response might contain markdown blocks
        clean_response = response.text.replace("```json", "").replace("```", "").strip()
        data = json.loads(clean_response)
        return data
    except Exception as e:
        print(f"Gemini Error: {e}")
        # Ensure we have a string for key_val before split
        safe_key = metrics.get("key") or "C Major"
        return {
            "mood": guess_mood(metrics.get("tempo", 0), safe_key.split()[-1]),
            "raga": metrics.get("raga") or "Unknown",
            "insight": f"Analysis error: {str(e)}"
        }

def analyze_song(file_path: str, hint: str = None):
    """Return a dictionary of musical attributes for the provided audio.

    The result combines locally computed heuristics with optional remote
    predictions from HuggingFace and Google's Gemini model.  To enable the
    remote calls set HF_API_TOKEN and/or GEMINI_API_KEY in your environment
    (e.g. in the .env file).
    """

    # basic analysis from librosa (hint currently unused but kept for
    # backwards compatibility)
    y, sr = librosa.load(file_path, sr=None, mono=True, duration=30)
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    tempo_val = float(tempo[0]) if isinstance(tempo, (list, tuple, np.ndarray)) else float(tempo)

    chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
    chroma_mean = np.mean(chroma, axis=1)
    key_name, scale_name = detect_key(chroma_mean)

    top_idx = np.argsort(chroma_mean)[-5:][::-1]
    notes_used = [NOTE_NAMES[i] for i in top_idx]

    block_size = 8
    raw_chords = []
    for i in range(0, chroma.shape[1], block_size):
        block = chroma[:, i:i+block_size]
        block_mean = np.mean(block, axis=1)
        chord = best_chord_for_chroma(block_mean)
        raw_chords.append(chord)
    smoothed = smooth_chords(raw_chords, min_len=2)
    progression = compress_progression(smoothed)
    chords_used = progression[:12]

    # --- IMPROVED ANALYSIS ---
    # Initialize result dictionary with base values
    result = {
        "bpm": round(tempo_val, 2),
        "key": f"{key_name} {scale_name}",
        "scale": scale_name,
        "notes": notes_used,
        "chords": chords_used,
        "progression": progression,
        "similar_songs": [],
    }

    # 1. Get high-fidelity metrics from specialized HF models
    hf_metrics = get_hf_metrics(file_path)
    
    # Update base fields if HF returned better data
    if hf_metrics.get("tempo"):
        try:
            # Handle list or float
            t = hf_metrics["tempo"]
            tempo_val = float(t[0]) if isinstance(t, list) else float(t)
            result["bpm"] = round(tempo_val, 2)
        except:
            pass
            
    if hf_metrics.get("key"):
        result["key"] = hf_metrics["key"]
        if " " in hf_metrics["key"]:
            result["scale"] = hf_metrics["key"].split()[-1]

    # 2. Get expert intelligence from Gemini
    # Pass all known info for analysis
    all_known = {
        **hf_metrics,
        "notes": notes_used,
        "librosa_tempo": round(tempo_val, 2),
        "librosa_key": f"{key_name} {scale_name}"
    }
    
    intel = call_gemini_intelligence(all_known)
    
    # Update results with expert info
    result["mood"] = intel.get("mood", "Unknown")
    result["raga"] = intel.get("raga", "Unknown")
    result["insight"] = intel.get("insight", "")
    result["genre"] = hf_metrics.get("genre", "Unknown")

    # PRIORITIZE GEMINI KEY: Gemini is the expert musicologist
    if intel.get("key"):
        result["key"] = intel["key"]
        if " " in intel["key"]:
            result["scale"] = intel["key"].split()[-1]
    
    # Preserve hf_metrics for debugging/frontend
    result["hf_metrics"] = hf_metrics

    return result