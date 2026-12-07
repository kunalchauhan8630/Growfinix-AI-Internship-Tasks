# Task 2: Automated AI Video Generation Pipeline

Growfinix AI Internship (Month 2)

A Python pipeline that turns a **text prompt** into a narrated MP4 video.

## How it works

1. User gives a topic/prompt
2. Gemini LLM writes a short slide script
3. gTTS creates a voice-over for each slide
4. Pillow draws gradient slide images with text
5. MoviePy adds zoom and fade effects and exports the final MP4

## Tech stack

Python, Google Gemini API, gTTS, MoviePy, Pillow, NumPy

## Setup

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Set your API key (get a free key from aistudio.google.com):

```powershell
$env:GEMINI_API_KEY="your_key_here"
```

## Run

```bash
python main.py "Benefits of yoga"
```

Output: `final_output.mp4`

If no API key is set, a default script is used so the pipeline still works.

## Sample output

See `sample_output.mp4` and the `screenshots/` folder.

## Author

Kunal Chauhan