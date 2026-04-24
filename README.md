# Music Intelligence Bot

This project lets you upload or stream songs and get musical analysis
(key, chords, mood, raga, etc.) powered by both local audio analysis and
optional AI services.

## Running the backend

```bash
cd backend
python3 -m venv venv        # create virtualenv if needed
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

The server listens on `http://127.0.0.1:5000`.

## Running the frontend

### React development

```bash
cd frontend
npm install        # only the first time
npm run dev
```

This starts Vite on port 3000 and opens your browser.

## Uploads

Files and downloaded YouTube audio are saved into `uploads/`.

## AI enhancements

You can optionally enable remote model predictions by setting
these environment variables in `backend/.env` or in your shell:

```dotenv
HF_API_TOKEN=your_huggingface_api_key_here
# or use HF_TOKEN for backward compatibility
# by default the code uses a Carnatic raga classifier (bedrock510/carnatic-raga-classifier)
# but you may override with any audio-compatible model name:
HF_AUDIO_MODEL=bedrock510/carnatic-raga-classifier
```

When enabled, the backend will send the audio file to the HuggingFace
inference API (using the specified `HF_AUDIO_MODEL`) and include the
returned labels in the `hf_classification` field of the analysis result.
Gemini is no longer used; all prediction logic relies on HuggingFace.

These additional fields are shown in the React UI under **HF Labels**.

## Notes

* You **must** serve the frontend over HTTP (see above); opening
  `index.html` directly will cause network requests to be blocked.
* The application does not currently index or search audio content;
  only metadata and analysis are stored locally in the browser's
  `localStorage`.
* Use with care: audio classification models may mislabel genres/ragas.

Enjoy building with music intelligence!