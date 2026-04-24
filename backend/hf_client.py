from gradio_client import Client, handle_file
import os
import logging

# Setup basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_hf_metrics(file_path):
    """
    Calls specialized Hugging Face models for high-accuracy musical metadata.
    Returns: {tempo, key, genre, chords, raga}
    """
    hf_token = os.getenv("HF_TOKEN") or os.getenv("HF_API_TOKEN")
    results = {
        "tempo": None,
        "key": None,
        "genre": None,
        "chords": None,
        "raga": None
    }
    
    # 1. Tempo & Key
    try:
        logger.info("Calling Tempo/Key model...")
        client = Client("Bedrock510/music-metadata-app", token=hf_token)
        res = client.predict(
            audio=handle_file(file_path),
            api_name="/predict"
        )
        # Bedrock510 returns a Markdown string, we need to parse it
        if isinstance(res, str):
            # Example: "BPM: 120\nKey: C Major"
            import re
            bpm_match = re.search(r"BPM:\s*(\d+\.?\d*)", res)
            key_match = re.search(r"Key:\s*([A-Ga-g\#b\s\w]+)", res)
            if bpm_match:
                results["tempo"] = float(bpm_match.group(1))
            if key_match:
                results["key"] = key_match.group(1).strip()
        elif isinstance(res, (list, tuple)) and len(res) >= 2:
            results["tempo"] = res[0]
            results["key"] = res[1]
    except Exception as e:
        logger.error(f"HF Tempo/Key error: {e}")

    # 2. Genre
    try:
        logger.info("Calling Genre model...")
        client = Client("ardneebwar/music-genre-classifier", token=hf_token)
        res = client.predict(
            filepath=handle_file(file_path),
            api_name="/predict"
        )
        if isinstance(res, dict):
            # Detailed label extraction
            label = res.get("label")
            if not label and "confidences" in res and len(res["confidences"]) > 0:
                label = res["confidences"][0].get("label")
            
            # If label is still a dict for some reason, drill down
            if isinstance(label, dict):
                label = label.get("label")
                
            results["genre"] = str(label) if label else "Unknown"
        elif isinstance(res, (list, tuple)) and len(res) > 0:
            results["genre"] = str(res[0])
        else:
            results["genre"] = str(res)
    except Exception as e:
        logger.error(f"HF Genre error: {e}")

    # 3. Chords
    try:
        logger.info("Calling Chords model...")
        client = Client("thimmapurammurali/song-to-chords", token=hf_token)
        res = client.predict(
            audio_file=handle_file(file_path),
            instrument_choice="Piano", 
            api_name="/predict"
        )
        results["chords"] = str(res)
    except Exception as e:
        logger.error(f"HF Chords error: {e}")

    # 4. Specialized Carnatic Raga (New!)
    try:
        logger.info("Calling Specialized Raga model...")
        client = Client("jeevster/carnatic-raga-classifier", token=hf_token)
        res = client.predict(
            k=5,
            audio=handle_file(file_path),
            api_name="/predict"
        )
        # The result from this space is often a dict with 'label' and 'confidences'
        if isinstance(res, dict):
            if "label" in res:
                results["raga"] = res["label"]
            elif "confidences" in res and len(res["confidences"]) > 0:
                results["raga"] = res["confidences"][0]["label"]
        elif isinstance(res, str):
            results["raga"] = res
        
        # If still None, maybe it's in a list
        if results["raga"] is None and isinstance(res, (list, tuple)) and len(res) > 0:
            results["raga"] = res[0]

    except Exception as e:
        logger.error(f"HF Raga error: {e}")

    return results
