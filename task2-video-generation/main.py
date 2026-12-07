"""
Task 2: Automated AI Video Generation Pipeline
Growfinix AI Internship

Pipeline:
    Text prompt -> LLM writes slide script -> gTTS voice-over
    -> styled slide images -> MoviePy video -> final MP4
"""

import os
import sys
import textwrap

import numpy as np
from gtts import gTTS
from moviepy import (
    AudioFileClip,
    CompositeVideoClip,
    ImageClip,
    concatenate_videoclips,
    vfx,
)
from PIL import Image, ImageDraw, ImageFont

# ------------------------------------------------------------------
# Configuration
# ------------------------------------------------------------------
WIDTH, HEIGHT = 1280, 720
FPS = 24
OUTPUT_FILE = "final_output.mp4"
WORK_DIR = "assets"
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

# Gradient colour pairs (top, bottom), one per slide, cycled
THEMES = [
    ((20, 10, 60), (120, 30, 140)),
    ((5, 30, 70), (20, 130, 170)),
    ((50, 10, 30), (190, 80, 40)),
    ((10, 40, 30), (40, 150, 100)),
]

FALLBACK_SCRIPT = [
    "Welcome to my AI video generator.",
    "It turns a simple text prompt into a narrated video.",
    "Thank you for watching.",
]


# ------------------------------------------------------------------
# Step 1: Script generation (LLM) with safe fallback
# ------------------------------------------------------------------
def generate_script(prompt: str) -> list[str]:
    """Ask Gemini for 4-5 short narration lines. Falls back to a default script."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("GEMINI_API_KEY not set -> using fallback script.")
        return FALLBACK_SCRIPT

    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        instruction = (
            "Write a short video narration about the topic below. "
            "Give exactly 5 lines, one short sentence per line (max 15 words each). "
            "No numbering, no bullets, no extra text.\n\n"
            f"Topic: {prompt}"
        )
        response = client.models.generate_content(
            model=GEMINI_MODEL, contents=instruction
        )
        lines = [ln.strip(" -*0123456789.") for ln in response.text.splitlines()]
        lines = [ln for ln in lines if ln]
        if len(lines) >= 2:
            return lines[:6]
    except Exception as exc:  # network, key, or model-name problems
        print(f"LLM call failed ({exc}) -> using fallback script.")

    return FALLBACK_SCRIPT


# ------------------------------------------------------------------
# Step 2: Voice-over
# ------------------------------------------------------------------
def create_voice(text: str, path: str) -> None:
    gTTS(text=text, lang="en", slow=False).save(path)


# ------------------------------------------------------------------
# Step 3: Slide image (gradient background + wrapped, centred text)
# ------------------------------------------------------------------
def load_font(size: int) -> ImageFont.FreeTypeFont:
    for name in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def make_gradient(top: tuple, bottom: tuple) -> Image.Image:
    t = np.linspace(0, 1, HEIGHT).reshape(-1, 1, 1)
    top_a, bottom_a = np.array(top), np.array(bottom)
    column = (top_a * (1 - t) + bottom_a * t).astype(np.uint8)
    frame = np.repeat(column, WIDTH, axis=1)
    return Image.fromarray(frame)


def create_slide_image(text: str, index: int, path: str) -> None:
    top, bottom = THEMES[index % len(THEMES)]
    img = make_gradient(top, bottom)
    draw = ImageDraw.Draw(img)
    font = load_font(56)

    lines = textwrap.wrap(text, width=30)
    line_height = 80
    y = (HEIGHT - line_height * len(lines)) // 2

    for line in lines:
        box = draw.textbbox((0, 0), line, font=font)
        x = (WIDTH - (box[2] - box[0])) // 2
        draw.text((x + 3, y + 3), line, font=font, fill=(0, 0, 0))  # shadow
        draw.text((x, y), line, font=font, fill=(255, 255, 255))
        y += line_height

    img.save(path)


# ------------------------------------------------------------------
# Step 4: Build one animated clip (slow zoom + fades + voice)
# ------------------------------------------------------------------
def build_clip(image_path: str, audio_path: str) -> CompositeVideoClip:
    audio = AudioFileClip(audio_path)
    duration = audio.duration + 0.6  # small pause between slides

    base = ImageClip(image_path).with_duration(duration)
    zoomed = base.resized(lambda t: 1 + 0.03 * t)  # slow zoom-in
    clip = CompositeVideoClip(
        [zoomed.with_position("center")], size=(WIDTH, HEIGHT)
    ).with_duration(duration)

    clip = clip.with_effects([vfx.FadeIn(0.4), vfx.FadeOut(0.4)])
    return clip.with_audio(audio)


# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------
def main() -> None:
    prompt = " ".join(sys.argv[1:]).strip() or input("Enter video topic/prompt: ").strip()
    if not prompt:
        print("A prompt is required.")
        return

    os.makedirs(WORK_DIR, exist_ok=True)

    print("\n[1/4] Generating script...")
    script = generate_script(prompt)
    for i, line in enumerate(script, 1):
        print(f"  Slide {i}: {line}")

    clips = []
    print("\n[2/4] Creating voice + slides...")
    for i, text in enumerate(script):
        audio_path = os.path.join(WORK_DIR, f"voice_{i}.mp3")
        image_path = os.path.join(WORK_DIR, f"slide_{i}.png")
        create_voice(text, audio_path)
        create_slide_image(text, i, image_path)
        clips.append(build_clip(image_path, audio_path))
        print(f"  Slide {i + 1} ready")

    print("\n[3/4] Combining clips...")
    final = concatenate_videoclips(clips, method="compose")

    print("\n[4/4] Exporting video...")
    final.write_videofile(OUTPUT_FILE, fps=FPS, codec="libx264", audio_codec="aac")

    print("\n===================================")
    print(f"VIDEO CREATED: {OUTPUT_FILE}")
    print("===================================")


if __name__ == "__main__":
    main()