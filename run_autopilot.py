#!/usr/bin/env python3
"""
AUTONOMOUS 2D DARK-MINIMALIST HORROR ANIMATION FACTORY (TRUE MOTION EDITION)
============================================================================
- 100% ORIGINAL viral "Household Survival Rules" stories via GEMINI_KEY_1 / GROQ_KEY_1.
- True Continuous 2D Character & Prop Animation (Walking strides, blinking/darting eyes,
  waving arms, tilting entity heads, expanding sound-wave ripples, turning deadbolts,
  rattling doorknobs, flickering lights, sliding notifications, and smooth camera zoom/pan).
- ZERO whistle/chirp SFX bug: Pure phase-integrated sub-bass & low-pass wooden foley.
- Studio Voice Pipeline: Kokoro (local, free) -> edge-tts fallback.
"""

import os
import sys
import json
import math
import time
import wave
import random
import shutil
import textwrap
import asyncio
import re
from concurrent.futures import ProcessPoolExecutor
import subprocess
from io import BytesIO
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

import numpy as np
import requests
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

# Ensure cairosvg is installed for true Cubic-Bezier SVG vector rendering
try:
    import cairosvg
    HAS_CAIRO = True
except Exception:
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "cairosvg"], check=True)
        import cairosvg
        HAS_CAIRO = True
    except Exception:
        HAS_CAIRO = False

try:
    import edge_tts
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "edge-tts"], check=True)
    import edge_tts

# ==============================================================================
# OUTPUT & CANVAS CONFIGURATION
# ==============================================================================
OUTPUT_DIR = Path("output")
WORK_DIR = Path("work_frames")
AUDIO_DIR = Path("work_audio")

W, H = 1920, 1080
FLOOR_Y = 895
FPS = 24
ANIM_FPS = FPS  # every output frame is drawn, so movement stays smooth

HUD_PREFIX = os.environ.get("CHANNEL_HUD_TAG", "REC // NIGHT 01").strip()

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "resource/fonts/MicrosoftYaHeiBold.ttc",
    "resource/fonts/TitanOne-Regular.ttf",
]
MONO_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
]


DISPLAY_FONTS = ["resource/fonts/Anton-Regular.ttf", "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"]


def get_font(size: int, mono: bool = False, display: bool = False) -> ImageFont.FreeTypeFont:
    candidates = DISPLAY_FONTS + FONT_CANDIDATES if display else MONO_CANDIDATES if mono else FONT_CANDIDATES
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def xml_escape(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = clamp((x - edge0) / max(1e-5, (edge1 - edge0)), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ==============================================================================
# 1. ORIGINAL STORY & SCENE DIRECTOR (GEMINI_KEY_1 / GROQ_KEY_1)
# ==============================================================================
STORY_PREMISES = [
    {
        "premise_id": "dog_hallway_3am",
        "title": "If Your Dog Ever Sits Facing Your Bedroom Door at 3:14 AM... DO NOT OPEN IT",
        "thumb_top_white": "DO NOT ",
        "thumb_top_red": "OPEN IT",
        "thumb_bubble_1": "Let me in...",
        "thumb_bubble_2": "Let me in...",
        "concept": "A late-night survival rules story where your dog suddenly wakes up, sits motionless facing your closed bedroom door, and something in the hallway starts mimicking a family member's voice asking you to unlock the door.",
    },
    {
        "premise_id": "three_knocks_window",
        "title": "If Someone Ever Knocks on Your Bedroom Door Three Times After 2 AM... STAY IN BED",
        "thumb_top_white": "STAY IN ",
        "thumb_top_red": "BED",
        "thumb_bubble_1": "Are you up?",
        "thumb_bubble_2": "Are you up?",
        "concept": "A tense psychological household horror story with 7 strict survival rules when a voice identical to your mother knocks three times after 2 AM and tests whether you are awake.",
    },
    {
        "premise_id": "kitchen_voice_call",
        "title": "If You Ever Hear Your Own Name Called From Downstairs at Night... LOCK YOUR DOOR",
        "thumb_top_white": "LOCK YOUR ",
        "thumb_top_red": "DOOR",
        "thumb_bubble_1": "Come downstairs...",
        "thumb_bubble_2": "Come downstairs...",
        "concept": "A chilling 7-rule household horror story where someone calls your name from the bottom of the stairs using your mom's voice, then walks up to your bedroom door to check if you're asleep.",
    },
]

SYSTEM_STORY_PROMPT = """You are the head writer and visual animation director for a top USA minimalist 2D dark-horror animation channel.
Create a 100% ORIGINAL, deeply unsettling first-person ("you") psychological "Household Survival Rules" horror story.
DO NOT copy "If Your Mom Ever Says Goodnight to You Twice". Write a fresh story based on the requested premise.

Return ONLY valid JSON (no markdown fences) with this exact structure:
{
  "title": "If ... [High CTR Viral Title]",
  "thumb_top_white": "1-3 word start of a warning written for THIS story",
  "thumb_top_red": "1-2 word punch word for THIS story",
  "thumb_bubble_1": "Short normal phrase",
  "thumb_bubble_2": "Short mimic phrase",
  "description": "YouTube SEO description...",
  "tags": ["scary stories", "horror animation", "rules horror"],
  "scenes": [
    {
      "id": 1,
      "type": "HALLWAY_3_DOORS",
      "hud": "NORMAL",
      "dur": 7.0,
      "sfx": "ambience",
      "narration": "Vivid, tense second-person narration (20-32 words)...",
      "params": {}
    }
  ]
}

CRITICAL VISUAL RULES:
- Generate between 28 and 34 scenes totaling 220 to 260 seconds.
- Every scene "type" MUST be one of these exact 20 visual templates:
  1. "HALLWAY_3_DOORS" -> params: {"mode": "empty" | "normal_parent" | "dark_entity_left" | "dark_entity_waves" | "yellow_eyed_figure", "red_bubble": "optional text"}
  2. "STAIRS_SCENE" -> params: {"bubble": "text", "is_entity": false}
  3. "BEDROOM_WIDE" -> params: {"child_state": "lying" | "head_up" | "under_blanket" | "standing_door" | "standing_door_sad", "red_bubbles": ["text"], "white_bubble": "text", "warm_window": false, "red_x_window": false, "show_bookshelf": false, "door_open_entity": false, "has_dog": false}
  4. "BED_CLOSEUP_LISTEN" -> params: {"sub_text": "-LISTEN CLOSELY.-"}
  5. "DUAL_COMPARISON" -> params: {"normal_text": "phrase", "entity_text": "phrase"}
  6. "RULE_CARD" -> params: {"rule": 3, "title": "CHECK UNDER THE DOOR"}
  7. "DOOR_GAP_CLOSEUP" -> params: {"sliding": false}
  8. "SPLIT_DOOR_CUTAWAY" -> params: {"mode": "eyes_under_gap" | "entity_standing" | "entity_listening", "red_bubble": "optional text"}
  9. "DOOR_LOCK_CLOSEUP" -> params: {"red_text": "LOCK IT NOW"}
  10. "PHONE_SCREEN" -> params: {"sender": "Mom", "msg": "Are you awake?", "time": "2:14 AM", "sub_green": "DO NOT REPLY"}
  11. "SPLIT_WALL_TWO_BEDS" -> params: {}
  12. "FLASHBACK_TABLE" -> params: {"bubble": "text", "with_sibling": false}
  13. "BEDROOM_EMPTY_NIGHTSTAND" -> params: {}
  14. "HALLWAY_2_DOORS" -> params: {"red_bubble": "optional text"}
  15. "KITCHEN_SCENE" -> params: {"adult": "normal" | "dark_head" | "creepy_smile" | "none", "kid": true, "bubble": "text", "red_bubble": "text"}
  16. "CAR_SCENE" -> params: {"mode": "normal" | "empty" | "entity_inside", "bubble": "text"}
  17. "HOUSE_EXTERIOR" -> params: {"mode": "quiet" | "figure_in_window" | "light_on", "bubble": "text"}
  18. "STREET_NIGHT" -> params: {"mode": "quiet" | "figure_far" | "figure_near", "bubble": "text"}
  19. "CLASSROOM_SCENE" -> params: {"adult": "normal" | "dark_head" | "creepy_smile", "bubble": "text", "red_bubble": "text"}
  20. "LIVING_ROOM_SCENE" -> params: {"adult": "normal" | "dark_head" | "creepy_smile" | "none", "kid": true, "bubble": "text", "red_bubble": "text"}
Optional on any scene: "eyes_glow": 3.0 (seconds after which the normal parent's eyes turn yellow, the tell) and "float_text": ["GROGGY", "CONFUSED"] (one-word feelings shown next to the child, switching halfway).
Write every rule as a short blunt command ("Stay in bed.", "Don't look out the window.") because each one is shown as a big text card; keep it to 7 words or fewer.
Use at least 6 different templates in every script and never the same template three scenes in a row.
- Optional on any scene starting a new rule (Rules 1 to 7): include `"rule_intro": {"num": 1, "title": "LOCK THE DOOR IMMEDIATELY"}` inside `"params"`.
- Progressively cover RULE 1 through RULE 7 with `"hud"` set to `"NORMAL"`, `"RULE 1"`, `"RULE 2"`, `"RULE 3"`, `"RULE 4"`, `"RULE 5"`, `"RULE 6"`, `"RULE 7"`, and `"AFTER"`.
- `"sfx"` must be one of: `"ambience"`, `"footsteps"`, `"knock"`, `"whisper"`, `"lock_click"`, `"heartbeat"`, `"phone_buzz"`, `"riser"`, `"sub_drop"`, `"clock_tick"`.
"""


def build_fallback_original_story(premise: Dict[str, str]) -> Dict[str, Any]:
    return {
        "title": "If Someone Knocks on Your Bedroom Door Three Times After 2 AM... DO NOT ANSWER",
        "thumb_top_white": "DO NOT ",
        "thumb_top_red": "ANSWER",
        "thumb_bubble_1": "Are you awake?",
        "thumb_bubble_2": "Are you awake?",
        "description": (
            "If you ever hear three slow knocks on your bedroom door after 2 AM, followed by a voice that sounds "
            "just like someone in your house... do not answer. Follow these 7 rules if you want to make it to morning.\n\n"
            "#horrorstories #animatedhorror #scarystories #ruleshorror #creepy"
        ),
        "tags": [
            "scary stories", "horror animation", "rules horror", "2d horror story",
            "creepy rules", "nightmare stories", "psychological horror", "dont answer the door"
        ],
        "scenes": [
            {"id": 1, "type": "HALLWAY_3_DOORS", "hud": "NORMAL", "dur": 7.0, "sfx": "ambience",
             "narration": "Every house makes strange settling noises after two in the morning. Most nights, the hallway outside your bedroom is completely empty and still.",
             "params": {"mode": "empty"}},
            {"id": 2, "type": "STAIRS_SCENE", "hud": "NORMAL", "dur": 7.5, "sfx": "footsteps",
             "narration": "Hours earlier, you watched your mom walk up the stairs, turn off the landing light, and tell you she was going straight to sleep.",
             "params": {"bubble": "See you in the morning!", "is_entity": False}},
            {"id": 3, "type": "BEDROOM_WIDE", "hud": "NORMAL", "dur": 7.0, "sfx": "clock_tick",
             "narration": "By two-fifteen, your room is pitch black except for the strip of yellow hallway light glowing beneath your closed bedroom door.",
             "params": {"child_state": "lying", "has_dog": True}},
            {"id": 4, "type": "BED_CLOSEUP_LISTEN", "hud": "NORMAL", "dur": 7.5, "sfx": "knock",
             "narration": "Then, three slow, measured knocks echo against your wooden door. Right after the third knock, a familiar voice calls out softly.",
             "params": {"sub_text": "-THREE SLOW KNOCKS.-"}},
            {"id": 5, "type": "DUAL_COMPARISON", "hud": "NORMAL", "dur": 8.0, "sfx": "whisper",
             "narration": "It uses her exact voice, down to the gentle sigh at the end. Except the cadence is too flat, and the pause between words feels rehearsed.",
             "params": {"normal_text": "Honey, are you up?", "entity_text": "Honey... are you up?"}},
            {"id": 6, "type": "HALLWAY_3_DOORS", "hud": "NORMAL", "dur": 7.0, "sfx": "footsteps",
             "narration": "If she had actually walked from her room, you would have heard her door latch click open. The hallway was dead silent before that knock.",
             "params": {"mode": "normal_parent"}},
            {"id": 7, "type": "HALLWAY_3_DOORS", "hud": "RULE 1", "dur": 8.0, "sfx": "riser",
             "narration": "Rule number one. Never say a single word back through the door. Whatever is standing in the hallway cannot open a closed door unless you acknowledge it.",
             "params": {"mode": "dark_entity_left", "rule_intro": {"num": 1, "title": "NEVER ANSWER THROUGH THE DOOR"}}},
            {"id": 8, "type": "BEDROOM_WIDE", "hud": "RULE 1", "dur": 7.5, "sfx": "whisper",
             "narration": "It will repeat the question a second time, slightly louder, pressing its mouth right against the gap near the doorframe.",
             "params": {"child_state": "head_up", "red_bubbles": ["Honey, are you up?"], "has_dog": True}},
            {"id": 9, "type": "FLASHBACK_TABLE", "hud": "RULE 1", "dur": 7.5, "sfx": "ambience",
             "narration": "It builds its vocabulary by listening through the vents during dinner, stitching together phrases it heard your family say earlier that evening.",
             "params": {"bubble": "Did you lock the back door?", "with_sibling": False}},
            {"id": 10, "type": "HALLWAY_3_DOORS", "hud": "RULE 2", "dur": 8.0, "sfx": "heartbeat",
             "narration": "Rule number two. Watch your dog or check the silence in the room. Animals never bark at it. Instead, they freeze and stare at the bottom hinge.",
             "params": {"mode": "dark_entity_waves", "rule_intro": {"num": 2, "title": "STAY COMPLETELY SILENT"}}},
            {"id": 11, "type": "BEDROOM_WIDE", "hud": "RULE 2", "dur": 7.5, "sfx": "heartbeat",
             "narration": "Hold your breath when you shift on the mattress. Even the rustle of sheets tells it exactly which side of the room your bed is on.",
             "params": {"child_state": "head_up", "has_dog": True}},
            {"id": 12, "type": "DOOR_LOCK_CLOSEUP", "hud": "RULE 2", "dur": 7.0, "sfx": "lock_click",
             "narration": "If your thumb is already near the deadbolt, turn it slowly without making a metallic click while the hallway is quiet.",
             "params": {"red_text": "LOCK IT SILENTLY"}},
            {"id": 13, "type": "RULE_CARD", "hud": "RULE 3", "dur": 6.0, "sfx": "sub_drop",
             "narration": "Rule number three. Always watch the strip of light underneath your bedroom door.",
             "params": {"rule": 3, "title": "WATCH THE LIGHT UNDER THE DOOR"}},
            {"id": 14, "type": "DOOR_GAP_CLOSEUP", "hud": "RULE 3", "dur": 7.5, "sfx": "ambience",
             "narration": "Look closely at the two dark breaks in the amber light. Human feet shift their weight naturally every few seconds.",
             "params": {"sliding": False}},
            {"id": 15, "type": "DOOR_GAP_CLOSEUP", "hud": "RULE 3", "dur": 7.5, "sfx": "footsteps",
             "narration": "When this thing moves away from the door, the shadows do not lift off the floorboards. They glide sideways like paper.",
             "params": {"sliding": True}},
            {"id": 16, "type": "BEDROOM_WIDE", "hud": "RULE 4", "dur": 8.0, "sfx": "riser",
             "narration": "Rule number four. The moment the shadows slide out of view, drop below your blanket line and keep your eyes off the floor gap.",
             "params": {"child_state": "under_blanket", "rule_intro": {"num": 4, "title": "HIDE BEFORE IT LOOKS UNDER"}}},
            {"id": 17, "type": "SPLIT_DOOR_CUTAWAY", "hud": "RULE 4", "dur": 8.0, "sfx": "whisper",
             "narration": "Because it has not actually left. It drops flat onto the hallway carpet and presses two pale yellow eyes against the crack under the door.",
             "params": {"mode": "eyes_under_gap"}},
            {"id": 18, "type": "BEDROOM_WIDE", "hud": "RULE 4", "dur": 7.0, "sfx": "heartbeat",
             "narration": "If it sees your ankles on the floor or catches you staring back at the crack, the brass doorknob will start rattling violently.",
             "params": {"child_state": "under_blanket"}},
            {"id": 19, "type": "BEDROOM_WIDE", "hud": "RULE 4", "dur": 7.5, "sfx": "knock",
             "narration": "Outside, its tone turns urgent and panicked, begging you to open the door because something is downstairs.",
             "params": {"child_state": "under_blanket", "red_bubbles": ["Open up, hurry!", "Please let me in!"]}},
            {"id": 20, "type": "SPLIT_DOOR_CUTAWAY", "hud": "RULE 4", "dur": 7.5, "sfx": "ambience",
             "narration": "Its body remains bent at a crooked angle in the hallway while it throws a terrified human voice straight into the wood.",
             "params": {"mode": "entity_standing", "red_bubble": "Something is in the house!"}},
            {"id": 21, "type": "HALLWAY_3_DOORS", "hud": "RULE 5", "dur": 7.5, "sfx": "phone_buzz",
             "narration": "Rule number five. Never reply to any text message that arrives while the shadow is outside your door.",
             "params": {"mode": "empty", "rule_intro": {"num": 5, "title": "NEVER REPLY TO NIGHT TEXTS"}}},
            {"id": 22, "type": "PHONE_SCREEN", "hud": "RULE 5", "dur": 8.0, "sfx": "phone_buzz",
             "narration": "Your phone screen will light up on the nightstand with a message from inside the house asking if you heard that noise.",
             "params": {"sender": "Mom", "msg": "Did you just knock on my door?", "time": "2:19 AM", "sub_green": "LEAVE IT UNREAD"}},
            {"id": 23, "type": "BEDROOM_EMPTY_NIGHTSTAND", "hud": "RULE 5", "dur": 7.0, "sfx": "ambience",
             "narration": "Leave the phone face up on the table. If the blue light of the screen reflects off your face, it knows you are still awake.",
             "params": {}},
            {"id": 24, "type": "HALLWAY_2_DOORS", "hud": "RULE 6", "dur": 8.0, "sfx": "footsteps",
             "narration": "Rule number six. Even if you hear footsteps move down the hall toward your sibling's or parents' room, do not step out to warn them.",
             "params": {"red_bubble": "Are you awake in there?", "rule_intro": {"num": 6, "title": "DO NOT LEAVE YOUR ROOM"}}},
            {"id": 25, "type": "SPLIT_WALL_TWO_BEDS", "hud": "RULE 6", "dur": 7.5, "sfx": "ambience",
             "narration": "Anyone truly fast asleep behind a closed door is invisible to it. It only hunts the person who reacts.",
             "params": {}},
            {"id": 26, "type": "BEDROOM_WIDE", "hud": "RULE 6", "dur": 7.5, "sfx": "heartbeat",
             "narration": "Sometimes it mimics a quiet conversation in the hallway just to trick you into pressing your ear against the door panel.",
             "params": {"child_state": "standing_door"}},
            {"id": 27, "type": "SPLIT_DOOR_CUTAWAY", "hud": "RULE 6", "dur": 8.0, "sfx": "whisper",
             "narration": "Because one inch of wood is the only thing separating your ear from its grinning face waiting on the other side.",
             "params": {"mode": "entity_listening"}},
            {"id": 28, "type": "BEDROOM_WIDE", "hud": "RULE 7", "dur": 8.0, "sfx": "clock_tick",
             "narration": "Rule number seven. Do not trust the first golden light that appears outside your bedroom window.",
             "params": {"child_state": "standing_door_sad", "warm_window": True, "rule_intro": {"num": 7, "title": "VERIFY THE WALL CLOCK BEFORE DAWN"}}},
            {"id": 29, "type": "BEDROOM_WIDE", "hud": "RULE 7", "dur": 7.5, "sfx": "riser",
             "narration": "If the glass glows like sunrise while your wall clock still reads three-thirty, look away from the window immediately.",
             "params": {"child_state": "head_up", "warm_window": True, "red_x_window": True, "show_bookshelf": True}},
            {"id": 30, "type": "BEDROOM_WIDE", "hud": "AFTER", "dur": 7.5, "sfx": "ambience",
             "narration": "Only when the clock passes six-thirty and real morning traffic hums in the distance is it finally safe to unlock the door.",
             "params": {"child_state": "standing_door", "door_open_entity": True, "white_bubble": "Morning! Did you sleep well?"}},
            {"id": 31, "type": "HALLWAY_3_DOORS", "hud": "AFTER", "dur": 7.5, "sfx": "whisper",
             "narration": "Your mom stands in the bright kitchen making coffee, swearing she never left her bed once during the night.",
             "params": {"mode": "yellow_eyed_figure", "red_bubble": "Why didn't you open the door?"}},
            {"id": 32, "type": "DOOR_LOCK_CLOSEUP", "hud": "AFTER", "dur": 7.5, "sfx": "lock_click",
             "narration": "Which is why tonight, before the clock hits two, you make sure the deadbolt clicks into place before the first knock ever comes.",
             "params": {"red_text": ""}},
        ],
    }


# Model chains: newest first. Providers retire model names, so keep more than one.
GEMINI_TEXT_MODELS = ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash"]
GROQ_TEXT_MODELS = ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"]


def llm_story(tag: str, system: str, user: str, temperature: float, valid) -> Any:
    """Try every key and model; return the first JSON story that passes `valid`, else None."""
    attempts = []
    for key_name in ["GEMINI_KEY_1", "GEMINI_KEY_2", "GEMINI_API_KEY"]:
        attempts += [(key_name, m, True) for m in GEMINI_TEXT_MODELS]
    for key_name in ["GROQ_KEY_1", "GROQ_KEY_2", "GROQ_API_KEY"]:
        attempts += [(key_name, m, False) for m in GROQ_TEXT_MODELS]
    for key_name, model, is_gemini in attempts:
        api_key = os.environ.get(key_name, "").strip()
        if not api_key:
            continue
        try:
            print(f"[{tag}] Requesting script from {key_name} ({model})...")
            if is_gemini:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
                headers = {"x-goog-api-key": api_key}
                payload = {
                    "systemInstruction": {"parts": [{"text": system}]},
                    "contents": [{"parts": [{"text": user}]}],
                    "generationConfig": {"temperature": temperature, "responseMimeType": "application/json"},
                }
            else:
                url = "https://api.groq.com/openai/v1/chat/completions"
                headers = {"Authorization": f"Bearer {api_key}"}
                payload = {
                    "model": model,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                    "temperature": temperature,
                    "response_format": {"type": "json_object"},
                }
                if "gpt-oss" in model:
                    payload["reasoning_effort"] = "low"
            r = requests.post(url, headers=headers, json=payload, timeout=180)
            if r.status_code != 200:
                print(f"[{tag}] {model} HTTP {r.status_code}: {' '.join(r.text.split())[:220]}")
                continue
            if is_gemini:
                txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            else:
                txt = r.json()["choices"][0]["message"]["content"]
            data = json.loads(txt.strip())
            if valid(data):
                print(f"[{tag}] Generated with {model}: '{data.get('title')}' ({len(data['scenes'])} scenes)")
                return data
            print(f"[{tag}] {model} returned a script outside the limits, trying next.")
        except Exception as e:
            print(f"[{tag}] {model} warning: {type(e).__name__}")
    return None


def _valid_long(data: Any) -> bool:
    try:
        scenes = data["scenes"]
        return bool(data["title"]) and len(scenes) >= 20 and all(str(sc["narration"]).strip() and sc["type"] for sc in scenes)
    except (KeyError, TypeError):
        return False


def generate_original_story() -> Dict[str, Any]:
    premise = random.choice(STORY_PREMISES)
    user_prompt = (
        f"Write a brand-new original story using this premise:\n"
        f"Title Idea: {premise['title']}\n"
        f"Concept: {premise['concept']}\n"
        f"Remember: output ONLY valid JSON matching the exact schema with 28-32 scenes."
    )

    data = llm_story("STORY", SYSTEM_STORY_PROMPT, user_prompt, 0.85, _valid_long)
    if data:
        return data

    print("[STORY] Using built-in original story script ('Three Knocks After 2 AM').")
    return build_fallback_original_story(premise)


# ==============================================================================
# 1B. SEPARATE SHORTS STORY (never reuses the long video script)
# ==============================================================================
SHORT_PREMISES = [
    "a text message arrives from your own phone number while you are lying in bed",
    "someone knocks back from the other side of a bedroom wall where nobody sleeps",
    "footsteps climb the stairs every night but always stop one step before the top",
    "your dog refuses to walk past one closed door in the hallway after midnight",
    "a family member calls goodnight from a room you know is empty",
    "the light under your bedroom door switches on although you live alone",
]


def _short_fallback(title: str, rule: str, scenes: List[Tuple[str, str, str, Dict[str, Any]]]) -> Dict[str, Any]:
    built = []
    for i, (stype, sfx, narration, params) in enumerate(scenes):
        built.append({"id": i + 1, "type": stype, "hud": "RULE 1" if stype == "RULE_CARD" else "SHORT",
                      "dur": 3.0, "sfx": sfx, "narration": narration, "params": params})
    return {
        "title": f"{title} #shorts",
        "description": f"{rule.title()}. #shorts #scarystories #ruleshorror #animatedhorror",
        "scenes": built,
    }


SHORT_FALLBACKS = [
    _short_fallback("If You Get A Text From Your Own Number", "never reply to yourself", [
        ("PHONE_SCREEN", "phone_buzz", "Your phone buzzes at two in the morning. The message is from your own number.",
         {"sender": "You", "msg": "Are you still in bed?", "time": "2:03 AM"}),
        ("BEDROOM_WIDE", "heartbeat", "You are in bed, and the phone has been in your hand all night.", {"child_state": "head_up"}),
        ("RULE_CARD", "sub_drop", "Rule one. Never reply to yourself.", {"rule": 1, "title": "NEVER REPLY TO YOURSELF"}),
        ("PHONE_SCREEN", "phone_buzz", "Another message appears. It says it can see you reading.",
         {"sender": "You", "msg": "I can see you reading this.", "time": "2:04 AM", "sub_green": "DO NOT TYPE"}),
        ("BEDROOM_WIDE", "knock", "Then someone knocks, and your own voice asks for the phone back.",
         {"child_state": "head_up", "red_bubbles": ["Give me my phone."]}),
    ]),
    _short_fallback("If The Wall Knocks Back At Night", "never knock twice", [
        ("SPLIT_WALL_TWO_BEDS", "knock", "You tap your bedroom wall once, and something taps back from the empty room.", {}),
        ("BED_CLOSEUP_LISTEN", "ambience", "Nobody has slept in that room since your brother moved out.", {"sub_text": "-TAP. TAP.-"}),
        ("RULE_CARD", "sub_drop", "Rule one. Never knock a second time.", {"rule": 1, "title": "NEVER KNOCK TWICE"}),
        ("BEDROOM_WIDE", "heartbeat", "If you answer again, it learns exactly where your pillow is.", {"child_state": "under_blanket"}),
        ("BEDROOM_WIDE", "whisper", "The next knock will not come from the wall. It comes from your door.",
         {"child_state": "head_up", "red_bubbles": ["Found you."]}),
    ]),
    _short_fallback("If Footsteps Stop Before The Top Stair", "do not count out loud", [
        ("STAIRS_SCENE", "footsteps", "Every night you hear someone climb the stairs, and stop one step before the top.",
         {"bubble": "Twelve...", "is_entity": True}),
        ("BEDROOM_WIDE", "clock_tick", "Your staircase has thirteen steps. You have counted them a hundred times.", {"child_state": "head_up"}),
        ("RULE_CARD", "sub_drop", "Rule one. Never say thirteen.", {"rule": 1, "title": "NEVER SAY THIRTEEN"}),
        ("DOOR_GAP_CLOSEUP", "heartbeat", "Tonight the steps did not stop. Two shadows are waiting under your door.", {"sliding": False}),
        ("BEDROOM_WIDE", "whisper", "And a quiet voice asks you to finish counting.",
         {"child_state": "under_blanket", "red_bubbles": ["What comes next?"]}),
    ]),
]

SHORT_SYSTEM_PROMPT = SYSTEM_STORY_PROMPT.split("CRITICAL VISUAL RULES:")[0] + """THIS IS A YOUTUBE SHORT. These limits replace any length mentioned above:
- Exactly 5 to 7 scenes. All narration together must be 70 to 115 words (under 55 seconds).
- Hook the viewer in the first sentence, give only 1 or 2 rules, end with a twist.
- "title" must end with " #shorts". Set "dur": 3.0 on every scene.
CRITICAL VISUAL RULES:""" + SYSTEM_STORY_PROMPT.split("CRITICAL VISUAL RULES:")[1].split("- Generate between")[0] + "- Every scene" + \
    SYSTEM_STORY_PROMPT.split("- Every scene", 1)[1].split("- Progressively cover")[0] + \
    '- "sfx" must be one of: "ambience", "footsteps", "knock", "whisper", "lock_click", "heartbeat", "phone_buzz", "riser", "sub_drop", "clock_tick".'


def _valid_short(data: Any) -> bool:
    try:
        scenes = data["scenes"]
        words = sum(len(str(sc["narration"]).split()) for sc in scenes)
        return bool(data["title"]) and 4 <= len(scenes) <= 8 and 50 <= words <= 125
    except (KeyError, TypeError):
        return False


def generate_short_story(long_title: str) -> Dict[str, Any]:
    premise = random.choice(SHORT_PREMISES)
    user_prompt = (
        f"Write a YouTube Short based on this premise: {premise}.\n"
        f"It must be a completely different story from the long video titled '{long_title}'. "
        "Do not reuse its situation, rules or ending. Output ONLY valid JSON."
    )
    data = llm_story("SHORT STORY", SHORT_SYSTEM_PROMPT, user_prompt, 0.9, _valid_short)
    if data:
        return data
    print("[SHORT STORY] Using a built-in Short script.")
    return random.choice(SHORT_FALLBACKS)


# ==============================================================================
# 2. TRUE SVG ANIMATION RIGS (CONTINUOUS CHARACTER & PROP MOTION)
# ==============================================================================
SVG_DEFS = """
<defs>
  <linearGradient id="skin"><stop offset="0%" stop-color="#E4E4E9"/><stop offset="100%" stop-color="#E4E4E9"/></linearGradient>
  <linearGradient id="deadSkin"><stop offset="0%" stop-color="#ECECF0"/><stop offset="100%" stop-color="#ECECF0"/></linearGradient>
  <radialGradient id="shadowSkin" cx="50%" cy="40%" r="65%">
    <stop offset="0%" stop-color="#2A2B35"/><stop offset="100%" stop-color="#050507"/>
  </radialGradient>
  <radialGradient id="socket" cx="50%" cy="50%" r="50%">
    <stop offset="0%" stop-color="#000000"/><stop offset="72%" stop-color="#050507"/><stop offset="100%" stop-color="#050507" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="vignette" cx="50%" cy="45%" r="72%">
    <stop offset="60%" stop-color="#000000" stop-opacity="0"/><stop offset="100%" stop-color="#000000" stop-opacity="0.5"/>
  </radialGradient>
  <linearGradient id="wallGrad" x1="0%" y1="0%" x2="0%" y2="100%">
    <stop offset="0%" stop-color="#050506"/><stop offset="100%" stop-color="#0D0E11"/>
  </linearGradient>
  <linearGradient id="floorGrad" x1="0%" y1="0%" x2="0%" y2="100%">
    <stop offset="0%" stop-color="#1B1C21"/><stop offset="45%" stop-color="#08080A"/><stop offset="100%" stop-color="#050507"/>
  </linearGradient>
  <filter id="softGlow" x="-40%" y="-40%" width="180%" height="180%">
    <feGaussianBlur stdDeviation="8" result="blur"/>
    <feMerge>
      <feMergeNode in="blur"/>
      <feMergeNode in="SourceGraphic"/>
    </feMerge>
  </filter>
  <filter id="eyeGlow" x="-100%" y="-100%" width="300%" height="300%">
    <feGaussianBlur stdDeviation="5.5" result="blur"/>
    <feMerge>
      <feMergeNode in="blur"/>
      <feMergeNode in="SourceGraphic"/>
    </feMerge>
  </filter>
  <radialGradient id="sconceGlow" cx="50%" cy="50%" r="50%">
    <stop offset="0%" stop-color="#FFE08A" stop-opacity="0.95"/>
    <stop offset="35%" stop-color="#FF9E3D" stop-opacity="0.45"/>
    <stop offset="100%" stop-color="#FF8000" stop-opacity="0.0"/>
  </radialGradient>
  <radialGradient id="redAura" cx="50%" cy="50%" r="50%">
    <stop offset="0%" stop-color="#E61919" stop-opacity="0.48"/>
    <stop offset="60%" stop-color="#B01010" stop-opacity="0.18"/>
    <stop offset="100%" stop-color="#000000" stop-opacity="0.0"/>
  </radialGradient>
  <linearGradient id="lampCone" x1="0%" y1="0%" x2="0%" y2="100%">
    <stop offset="0%" stop-color="#FFD470" stop-opacity="0.42"/>
    <stop offset="100%" stop-color="#FF9920" stop-opacity="0.03"/>
  </linearGradient>
  <linearGradient id="doorSpill" x1="0%" y1="0%" x2="0%" y2="100%">
    <stop offset="0%" stop-color="#FFAE38" stop-opacity="0.90"/>
    <stop offset="45%" stop-color="#D97818" stop-opacity="0.38"/>
    <stop offset="100%" stop-color="#000000" stop-opacity="0.0"/>
  </linearGradient>
  <linearGradient id="warmWindowGrad" x1="0%" y1="0%" x2="0%" y2="100%">
    <stop offset="0%" stop-color="#FFB84D" stop-opacity="0.95"/>
    <stop offset="100%" stop-color="#CC6614" stop-opacity="0.85"/>
  </linearGradient>
</defs>
"""


def is_blinking(t_sec: float, seed: float = 0.0) -> bool:
    """Natural eye blink every ~2.7 seconds lasting 0.14s."""
    cycle = (t_sec + seed) % 2.75
    return 2.55 <= cycle <= 2.70


# Every video gets its own cast. make_cast() fills CAST before rendering starts.
CAST: Dict[str, Any] = {
    "kid_hair": "spiky", "kid_outfit": "buttons", "kid_glasses": False, "kid_size": 1.0,
    "adult": "woman", "adult_hair": "bob", "adult_glasses": False, "adult_size": 1.0,
    "hair": "#B9BAC2", "creepy": ["grin", "hollow"], "entity_body": "mimic",
    "cloth": "#C9CBD8", "adult_cloth": "#9FA6C0",
}
CLOTHES = ["#F3F3F6", "#DADCE6", "#E8DEDE", "#DCE6E0", "#EAE4D4", "#E0DCEA"]
KID_HAIR = ["spiky", "curly", "side_part", "pigtails", "beanie", "tuft", "bowl"]
KID_OUTFITS = ["buttons", "stripes", "pocket", "star"]
WOMAN_HAIR = ["bob", "long", "bun", "ponytail", "curly"]
MAN_HAIR = ["short", "bald", "side_part", "curly"]
HAIR_SHADES = ["#8E909C", "#6E7080", "#B09C86", "#7D6355", "#5F6E8A", "#8F5C57"]
CREEPY_FACES = ["grin", "hollow", "scream", "many_eyes", "stitched", "one_eye"]


def make_cast(story: Dict[str, Any]) -> Dict[str, Any]:
    """Picks fresh characters for one video; adult type follows who the narration talks about."""
    text = " ".join(str(sc.get("narration", "")) for sc in story.get("scenes", [])).lower()
    count = lambda pattern: len(re.findall(pattern, text))
    men = count(r"\b(dad|daddy|father|grandpa|grandfather|brother|uncle|husband)\b")
    women = count(r"\b(mom|mum|mother|mommy|grandma|grandmother|sister|aunt|wife)\b")
    adult = "man" if men > women else "woman" if women else random.choice(["woman", "man"])
    elder = bool(re.search(r"\bgrand(ma|pa|mother|father)\b", text))
    return {
        "kid_hair": random.choice(KID_HAIR),
        "kid_outfit": random.choice(KID_OUTFITS),
        "kid_glasses": random.random() < 0.25,
        "kid_size": random.uniform(0.92, 1.08),
        "adult": adult,
        "adult_hair": random.choice(MAN_HAIR if adult == "man" else WOMAN_HAIR),
        "adult_glasses": elder or random.random() < 0.2,
        "adult_size": random.uniform(0.94, 1.08),
        "hair": "#D5D6DC" if elder else random.choice(HAIR_SHADES),
        "creepy": random.sample(CREEPY_FACES, 2),
        "entity_body": random.choice(["mimic", "lanky", "stretched", "spider"]),
        "cloth": random.choice(CLOTHES),
        "adult_cloth": random.choice(CLOTHES),
    }


def use_cast(cast: Dict[str, Any]):
    CAST.clear()
    CAST.update(cast)


def svg_glasses(px: float, py: float, s: float) -> str:
    return (f'<g fill="none" stroke="#3A3B45" stroke-width="{3*s:.1f}">'
            f'<circle cx="{px - 12*s:.1f}" cy="{py:.1f}" r="{10*s:.1f}"/><circle cx="{px + 12*s:.1f}" cy="{py:.1f}" r="{10*s:.1f}"/>'
            f'<path d="M {px - 2*s:.1f},{py:.1f} L {px + 2*s:.1f},{py:.1f}"/></g>')


def svg_hair(px: float, py: float, s: float, style: str, r: float, color: str, outline: str = "#15161C") -> Tuple[str, str]:
    """Returns (behind_head, over_head) SVG for a hair style on a head of radius r."""
    def path(d: str) -> str:
        pts = re.sub(r"(-?[\d.]+),(-?[\d.]+)",
                     lambda m: f"{px + float(m.group(1))*r*s:.1f},{py + float(m.group(2))*r*s:.1f}", d)
        return f'<path d="{pts}" fill="{color}" stroke="{outline}" stroke-width="{max(1.5, 2.6*s):.1f}" stroke-linejoin="round"/>'

    def dot(x: float, y: float, rad: float) -> str:
        return f'<circle cx="{px + x*r*s:.1f}" cy="{py + y*r*s:.1f}" r="{rad*r*s:.1f}" fill="{color}" stroke="{outline}" stroke-width="1.5"/>'

    cap = path("M -1.0,-0.2 C -0.9,-1.3 0.9,-1.3 1.0,-0.2 Q 0.3,-0.75 -1.0,-0.2 Z")
    if style == "spiky":
        return "", path("M -0.98,-0.22 C -0.9,-1.25 0.8,-1.35 0.98,-0.3 L 0.6,-0.58 L 0.35,-0.38 L 0.05,-0.65 L -0.28,-0.45 L -0.55,-0.6 Z") \
            + path("M -0.1,-1.05 L 0.05,-1.42 L 0.2,-1.1 L 0.48,-1.32 L 0.5,-0.95 Z")
    if style == "curly":
        return "", "".join(dot(x, y, 0.36) for x, y in [(-0.8, -0.55), (-0.45, -0.88), (0.0, -1.0), (0.45, -0.88), (0.8, -0.55)])
    if style == "side_part":
        return "", path("M -1.02,-0.1 C -1.1,-1.35 1.0,-1.4 1.02,-0.25 Q 0.2,-0.35 -0.35,-0.85 Q -0.55,-0.35 -1.02,-0.1 Z")
    if style == "pigtails":
        return dot(-1.05, -0.6, 0.42) + dot(1.05, -0.6, 0.42), cap
    if style == "beanie":
        return "", path("M -1.03,-0.38 C -1.0,-1.5 1.0,-1.5 1.03,-0.38 Z") + path("M -1.08,-0.52 L 1.08,-0.52 L 1.05,-0.28 L -1.05,-0.28 Z") + dot(0.0, -1.28, 0.2)
    if style == "tuft":
        return "", path("M -0.2,-0.95 Q -0.1,-1.6 0.5,-1.45 Q 0.15,-1.3 0.25,-0.95 Z")
    if style == "bowl":
        return "", path("M -1.06,0.0 C -1.2,-1.45 1.2,-1.45 1.06,0.0 L 0.75,-0.42 L -0.75,-0.42 Z")
    if style == "bob":
        return path("M -1.3,0.7 C -1.5,-1.7 1.5,-1.7 1.3,0.7 L 0.8,0.55 L -0.8,0.55 Z"), cap
    if style == "long":
        return path("M -1.15,1.9 C -1.6,-1.8 1.6,-1.8 1.15,1.9 L 0.6,1.5 L -0.6,1.5 Z"), cap
    if style == "bun":
        return dot(0.0, -1.15, 0.45), cap
    if style == "ponytail":
        return path("M 0.5,-0.8 Q 1.9,-0.7 1.5,1.0 Q 1.25,0.1 0.7,0.0 Z"), cap
    if style == "short":
        return "", cap
    return "", ""  # bald


INK = "#000000"


def path_at(px: float, py: float, k: float, d: str) -> str:
    """Scales an SVG path written in unit coordinates around (px, py)."""
    return re.sub(r"(-?[\d.]+),(-?[\d.]+)", lambda m: f"{px + float(m.group(1))*k:.1f},{py + float(m.group(2))*k:.1f}", d)


def limb(d: str, width: float, color: str) -> str:
    """Outlined rounded limb."""
    common = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'
    return (f'<path d="{d}" {common} stroke="{INK}" stroke-width="{width + max(3.0, width*0.32):.1f}"/>'
            f'<path d="{d}" {common} stroke="{color}" stroke-width="{width:.1f}"/>')


def svg_hand(x: float, y: float, r: float, thumb: int = 1) -> str:
    return (f'<circle cx="{x + thumb*r*0.85:.1f}" cy="{y - r*0.35:.1f}" r="{r*0.48:.1f}" fill="url(#skin)" stroke="{INK}" stroke-width="{r*0.22:.1f}"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="url(#skin)" stroke="{INK}" stroke-width="{r*0.24:.1f}"/>')


def svg_face(px: float, py: float, r: float, emotion: str, look: float, t_sec: float, seed: float = 0.0) -> str:
    """Eyes, brows and mouth. emotion: calm, smile, scared, sad, sleep."""
    k = r / 40.0
    ox = look * 5 + math.sin(t_sec * 1.9 + seed) * 1.6
    out = ""
    closed = emotion == "sleep" or is_blinking(t_sec, seed)
    for side in (-1, 1):
        ex, ey = px + (side * 14 + ox) * k, py + 2 * k
        if closed:
            out += f'<path d="{path_at(ex, ey, k, "M -8,0 Q 0,6 8,0")}" fill="none" stroke="{INK}" stroke-width="{3.2*k:.1f}" stroke-linecap="round"/>'
        elif emotion == "scared":
            tremble = math.sin(t_sec * 19.0 + side) * 0.7
            out += (f'<ellipse cx="{ex:.1f}" cy="{ey:.1f}" rx="{10.5*k:.1f}" ry="{12*k:.1f}" fill="#FFFFFF" stroke="{INK}" stroke-width="{2.8*k:.1f}"/>'
                    f'<circle cx="{ex + (look*2.5 + tremble)*k:.1f}" cy="{ey + 1*k:.1f}" r="{4.2*k:.1f}" fill="{INK}"/>'
                    f'<circle cx="{ex + (look*2.5 + tremble - 1.5)*k:.1f}" cy="{ey - 1*k:.1f}" r="{1.4*k:.1f}" fill="#FFFFFF"/>')
        else:
            out += (f'<ellipse cx="{ex:.1f}" cy="{ey:.1f}" rx="{5.6*k:.1f}" ry="{7.8*k:.1f}" fill="{INK}"/>'
                    f'<circle cx="{ex - 1.8*k:.1f}" cy="{ey - 3*k:.1f}" r="{2.1*k:.1f}" fill="#FFFFFF"/>')
        if emotion in ("scared", "sad"):
            lift = math.sin(t_sec * 4.0) * 1.2
            brow = f"M {-9*side},{-17 - lift} L {8*side},{-12 - lift}" if side > 0 else f"M 8,{-17 - lift} L -9,{-12 - lift}"
            out += f'<path d="{path_at(ex, ey, k, brow)}" stroke="{INK}" stroke-width="{3.4*k:.1f}" stroke-linecap="round" fill="none"/>'
    mx, my = px + ox * k, py + 22 * k
    if emotion == "scared":
        h = 8.5 + math.sin(t_sec * 6.0) * 1.5
        out += (f'<ellipse cx="{mx:.1f}" cy="{my:.1f}" rx="{6.5*k:.1f}" ry="{h*k:.1f}" fill="#20121A" stroke="{INK}" stroke-width="{2*k:.1f}"/>'
                f'<ellipse cx="{mx:.1f}" cy="{my + (h - 3.5)*k:.1f}" rx="{3.8*k:.1f}" ry="{2.4*k:.1f}" fill="#8A5560"/>')
        drop = ((t_sec * 11.0) % 15.0)
        out += f'<path d="{path_at(px - look*31*k, py + (drop - 16)*k, k, "M 0,-9 C -9,5 -5,10 0,10 C 5,10 9,5 0,-9 Z")}" fill="#A9DBFF" stroke="{INK}" stroke-width="{1.5*k:.1f}"/>'
    else:
        mouth = {"smile": "M -11,-2 Q 0,10 11,-2", "sad": "M -9,4 Q 0,-5 9,4", "sleep": "M -5,0 Q 0,3 5,0"}.get(emotion, "M -7,0 Q 0,4 7,0")
        out += f'<path d="{path_at(mx, my, k, mouth)}" fill="none" stroke="{INK}" stroke-width="{3.2*k:.1f}" stroke-linecap="round"/>'
    return out


def svg_kid_head(px: float, py: float, s: float, emotion: str = "calm", look: float = 1.0, t_sec: float = 0.0, seed: float = 0.4) -> str:
    """Big shaded head wearing this video's hair style, with its face."""
    s *= CAST["kid_size"]
    r = 40 * s
    back, front = svg_hair(px, py, s, CAST["kid_hair"], 40, CAST["hair"])
    ears = "".join(f'<circle cx="{px + side*r*0.99:.1f}" cy="{py + r*0.14:.1f}" r="{r*0.17:.1f}" fill="url(#skin)" stroke="{INK}" stroke-width="{2.6*s:.1f}"/>' for side in (-1, 1))
    glasses = svg_glasses(px + look * 4 * s, py + 2 * s, s * 1.15) if CAST["kid_glasses"] else ""
    return (f'{back}{ears}<circle cx="{px:.1f}" cy="{py:.1f}" r="{r:.1f}" fill="url(#skin)" stroke="{INK}" stroke-width="{3*s:.1f}"/>'
            f'{svg_face(px, py, r, emotion, look, t_sec, seed)}{front}{glasses}')


def svg_kid_outfit(px: float, neck_y: float, s: float) -> str:
    c = INK
    style = CAST["kid_outfit"]
    if style == "stripes":
        return "".join(f'<path d="M {px - 24*s:.1f},{neck_y + y*s:.1f} Q {px:.1f},{neck_y + (y + 5)*s:.1f} {px + 24*s:.1f},{neck_y + y*s:.1f}" stroke="#FFFFFF" stroke-opacity="0.75" stroke-width="{6*s:.1f}" fill="none"/>' for y in (20, 36, 52))
    if style == "pocket":
        return f'<path d="{path_at(px, neck_y, s, "M -16,42 L 16,42 L 20,60 L -20,60 Z")}" fill="#FFFFFF" fill-opacity="0.35" stroke="{c}" stroke-width="{2.6*s:.1f}" stroke-linejoin="round"/>'
    if style == "star":
        pts = " ".join(f"{px + math.sin(i*math.pi/5)*(14 if i % 2 == 0 else 6)*s:.1f},{neck_y + 36*s - math.cos(i*math.pi/5)*(14 if i % 2 == 0 else 6)*s:.1f}" for i in range(10))
        return f'<polygon points="{pts}" fill="#FFFFFF" stroke="{c}" stroke-width="{2.4*s:.1f}" stroke-linejoin="round"/>'
    return (f'<path d="{path_at(px, neck_y, s, "M 0,10 L 0,62")}" stroke="{c}" stroke-width="{2.4*s:.1f}"/>'
            + "".join(f'<circle cx="{px + 7*s:.1f}" cy="{neck_y + y*s:.1f}" r="{3*s:.1f}" fill="#FFFFFF" stroke="{c}" stroke-width="{1.6*s:.1f}"/>' for y in (20, 36, 52)))


def svg_floor_shadow(px: float, floor_y: float, rx: float, t_sec: Optional[float] = None) -> str:
    """Soft contact shadow; optional subtle pulse is used only for breathing characters."""
    if t_sec is None or not math.isfinite(t_sec):
        return f'<ellipse cx="{px:.1f}" cy="{floor_y + 4:.1f}" rx="{rx:.1f}" ry="{rx*0.14:.1f}" fill="#000000" opacity="0.55"/>'
    breath = math.sin(t_sec * 3.2)
    pulse = 1.0 + 0.018 * breath
    opacity = 0.52 + 0.018 * breath
    return f'<ellipse cx="{px:.1f}" cy="{floor_y + 4:.1f}" rx="{rx*pulse:.1f}" ry="{rx*0.14*pulse:.1f}" fill="#000000" opacity="{opacity:.3f}"/>'



def svg_creepy_face(px: float, py: float, s: float, kind: str, t_sec: float) -> str:
    """The entity's face on a head of radius 40*s. Each video uses two: an early one and a worse one."""
    k = s
    pulse = 1.0 + math.sin(t_sec * 6.0) * 0.14

    def socket(x: float, y: float, rx: float, ry: float, tilt: float = 0.0) -> str:
        cx, cy = px + x*k, py + y*k
        return f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx*k:.1f}" ry="{ry*k:.1f}" fill="url(#socket)" transform="rotate({tilt} {cx:.1f} {cy:.1f})"/>'

    def pin(x: float, y: float, rad: float, color: str) -> str:
        jx = math.sin(t_sec * 11.0 + x) * 0.6
        return f'<circle cx="{px + (x + jx)*k:.1f}" cy="{py + y*k:.1f}" r="{rad*k*pulse:.1f}" fill="{color}" filter="url(#eyeGlow)"/>'

    def line(d: str, color: str = INK, width: float = 2.0) -> str:
        return f'<path d="{path_at(px, py, k, d)}" fill="none" stroke="{color}" stroke-width="{width*k:.1f}" stroke-linecap="round" stroke-linejoin="round"/>'

    def jaw(width: float, top: float, bottom: float, count: int, tooth: float) -> str:
        """A wide open mouth lined with uneven needle teeth along both lips."""
        shape = f"M {-width},{top} Q 0,{top + 9} {width},{top} Q {width*0.55},{bottom} 0,{bottom} Q {-width*0.55},{bottom} {-width},{top} Z"
        out = f'<path d="{path_at(px, py, k, shape)}" fill="#07040A" stroke="{INK}" stroke-width="{2.4*k:.1f}"/>'
        for i in range(count):
            u = -1 + 2 * (i + 0.5) / count
            x, w = u * width * 0.92, width / count * 0.95
            y_top = top + 4.5 * (1 - u*u) + 0.6
            y_bot = top + (bottom - top) * (1 - abs(u) ** 1.7) - 0.4
            length = tooth * (0.55 + 0.45 * abs(math.sin(i * 2.3)))
            length = min(length, max(1.5, (y_bot - y_top) * 0.62))
            for tri in (f"M {x - w},{y_top} L {x + w*0.15},{y_top + length} L {x + w},{y_top} Z",
                        f"M {x - w*0.8},{y_bot} L {x - w*0.1},{y_bot - length*0.8} L {x + w*0.8},{y_bot} Z"):
                out += f'<path d="{path_at(px, py, k, tri)}" fill="#EDE8DA" stroke="{INK}" stroke-width="{0.7*k:.1f}"/>'
        return out

    gape = math.sin(t_sec * 3.4) * 2.5
    cracks = line("M -8,-39 L -5,-30 L -10,-24 L -7,-19", "#2A2B35", 1.2) + line("M 31,-22 L 24,-17 L 27,-9", "#2A2B35", 1.1)
    if kind == "hollow":
        drips = "".join(f'<path d="{path_at(px, py, k, f"M {x - 2.2},4 L {x - 0.8},{y} Q {x},{y + 4} {x + 0.8},{y} L {x + 2.2},4 Z")}" fill="#050507"/>'
                        for x, y in ((-18, 24), (-11, 15), (13, 19), (19, 29)))
        return (cracks + socket(-15, -3, 14, 18, 8) + socket(15, -3, 14, 18, -8) + drips
                + pin(-14, -2, 2.0, "#FF3535") + pin(14, -2, 2.0, "#FF3535")
                + f'<ellipse cx="{px + 2*k:.1f}" cy="{py + 26*k:.1f}" rx="{6*k:.1f}" ry="{(7 + gape)*k:.1f}" fill="#07040A" stroke="{INK}" stroke-width="{2*k:.1f}"/>')
    if kind == "scream":
        return (cracks + socket(-14, -13, 11, 11) + socket(14, -13, 11, 11) + pin(-14, -13, 1.8, "#FFFFFF") + pin(14, -13, 1.8, "#FFFFFF")
                + jaw(17, 2, 50 + gape * 3, 7, 12))
    if kind == "many_eyes":
        out = cracks
        for i, (x, y, r) in enumerate([(-17, -7, 10), (14, -16, 8), (19, 5, 7.5), (-6, -24, 5.5), (1, -2, 5), (-22, 14, 4.5)]):
            wob = math.sin(t_sec * 2.6 + i * 2.0) * r * 0.28
            out += (socket(x, y, r * 1.5, r * 1.45)
                    + f'<circle cx="{px + x*k:.1f}" cy="{py + y*k:.1f}" r="{r*k:.1f}" fill="#F2ECD8" stroke="{INK}" stroke-width="{1.4*k:.1f}"/>'
                    + pin(x + wob, y, r * 0.5, "#FFB300")
                    + f'<ellipse cx="{px + (x + wob)*k:.1f}" cy="{py + y*k:.1f}" rx="{r*0.14*k:.1f}" ry="{r*0.46*k:.1f}" fill="#000"/>')
        return out + jaw(15, 19, 33 + gape, 7, 7)
    if kind == "stitched":
        crosses = line("M -23,-14 L -8,0 M -8,-14 L -23,0 M 8,-14 L 23,0 M 23,-14 L 8,0", "#E8E2D4", 2.6)
        stitches = "".join(line(f"M {x - 2},{y - 8} L {x + 2},{y + 8}", "#E8E2D4", 1.8) for x, y in ((-28, 13), (-19, 19), (-9, 23), (1, 24), (11, 23), (21, 19), (29, 13)))
        return (cracks + socket(-15, -7, 15, 14) + socket(15, -7, 15, 14) + crosses
                + line("M -36,7 Q -18,24 0,24 Q 18,24 36,7", "#07040A", 6.5) + stitches)
    if kind == "one_eye":
        veins = "".join(line(d, "#A8313C", 0.9) for d in ("M -20,-8 L -12,-10 L -8,-8", "M -19,2 L -11,-1", "M 20,-12 L 12,-9 L 9,-11", "M 19,0 L 11,-3"))
        look = math.sin(t_sec * 1.6) * 5
        return (cracks + socket(0, -7, 29, 22)
                + f'<ellipse cx="{px:.1f}" cy="{py - 7*k:.1f}" rx="{22*k:.1f}" ry="{16*k:.1f}" fill="#F2ECD8" stroke="{INK}" stroke-width="{2*k:.1f}"/>' + veins
                + pin(look, -7, 8.0, "#FFB300")
                + f'<ellipse cx="{px + look*k:.1f}" cy="{py - 7*k:.1f}" rx="{2.2*k:.1f}" ry="{7.4*k:.1f}" fill="#000"/>'
                + jaw(21, 17, 33 + gape, 9, 8))
    # grin: tilted hollow eyes and a mouth that runs almost ear to ear
    return (cracks + socket(-15, -10, 14, 11, 22) + socket(15, -10, 14, 11, -22)
            + pin(-14, -9, 3.4, "#FFE600") + pin(14, -9, 3.4, "#FFE600")
            + jaw(34, 4, 32 + gape, 13, 11) + line("M -34,4 L -38,-1 M 34,4 L 38,-1", INK, 2.2))


def svg_protagonist_standing(
    cx: float,
    floor_y: float,
    scale: float = 1.0,
    scared: bool = True,
    sad: bool = False,
    facing: int = 1,
    yellow_eyes: bool = False,
    t_sec: float = 0.0,
    walking: bool = False,
) -> str:
    """The child: shaded head, pyjamas, two-part arms with hands, legs and feet."""
    s = scale
    breath = math.sin(t_sec * 3.2) * 2.2 * s
    shiver = math.sin(t_sec * 28.0) * 1.4 * s if scared else 0.0
    bob = abs(math.sin(t_sec * 6.5)) * 6.0 * s if walking else 0.0
    px = cx + shiver
    head_y = floor_y - 170 * s + breath - bob
    neck_y = floor_y - 132 * s + breath - bob
    hip_y = floor_y - 60 * s - bob * 0.5
    stride = math.sin(t_sec * 6.5) * 15.0 * s if walking else 0.0
    cloth = CAST["cloth"]

    legs = ""
    for side in (-1, 1):
        phase = t_sec * 6.5 + (math.pi if side > 0 else 0.0)
        lift = max(0.0, math.sin(phase)) * 11.0 * s if walking else 0.0
        fx = px + side * 15 * s - side * stride
        if walking:
            knee_x = (px + side * 12 * s + fx) * 0.5
            knee_y = floor_y - 34 * s - lift * 0.55
            leg_path = (
                f"M {px + side*12*s:.1f},{hip_y - 4*s:.1f} "
                f"Q {knee_x:.1f},{knee_y:.1f} {fx:.1f},{floor_y - 8*s - lift:.1f}"
            )
        else:
            leg_path = f"M {px + side*12*s:.1f},{hip_y - 4*s:.1f} L {fx:.1f},{floor_y - 8*s:.1f}"
        legs += limb(leg_path, 17 * s, "#6C6F80")
        legs += f'<ellipse cx="{fx + facing*6*s:.1f}" cy="{floor_y - 5*s - lift:.1f}" rx="{14*s:.1f}" ry="{7*s:.1f}" fill="url(#skin)" stroke="{INK}" stroke-width="{2.6*s:.1f}"/>'
    torso = (f'<path d="{path_at(px, neck_y, s, "M -25,4 Q 0,-8 25,4 Q 34,40 29,76 Q 0,84 -29,76 Q -34,40 -25,4 Z")}" fill="{cloth}" stroke="{INK}" stroke-width="{3*s:.1f}"/>'
             + svg_kid_outfit(px, neck_y, s))
    arms = ""
    sway = math.sin(t_sec * 3.2) * 3.0 * s
    for side in (-1, 1):
        sx, sy = px + side * 24 * s, neck_y + 14 * s
        if scared:  # hands clutched under the chin
            elbow, hand = (px + side * 43 * s, neck_y + 50 * s), (px + side * 11 * s, neck_y + 30 * s + sway * side)
        else:
            swing = stride * 0.7 * side
            elbow, hand = (px + side * 38 * s, neck_y + 40 * s), (px + side * 40 * s + swing, neck_y + 66 * s)
        arms += limb(f"M {sx:.1f},{sy:.1f} Q {elbow[0]:.1f},{elbow[1]:.1f} {hand[0]:.1f},{hand[1]:.1f}", 13 * s, cloth)
        arms += svg_hand(hand[0], hand[1], 8.5 * s, -side)

    emotion = "scared" if scared else "sad" if sad else "calm"
    head = svg_kid_head(px, head_y, s, "calm" if yellow_eyes else emotion, facing, t_sec)
    if yellow_eyes:  # the copy of the child: hollow eyes and a grin
        head += svg_creepy_face(px, head_y, s * CAST["kid_size"], "grin", t_sec)
    return f'<g>{svg_floor_shadow(px, floor_y, 52*s, t_sec)}{legs}{torso}{head}{arms}</g>'


def svg_head_in_bed(
    cx: float,
    cy: float,
    scale: float = 1.0,
    scared: bool = True,
    facing: int = 1,
    t_sec: float = 0.0,
) -> str:
    """Child propped up in bed: shoulders and head. The blanket is drawn over the lower body."""
    s = scale
    shiver = math.sin(t_sec * 26.0) * 1.1 * s if scared else 0.0
    px, py = cx + shiver, cy + math.sin(t_sec * 3.0) * 1.6 * s
    torso = ""
    if scared:
        torso = f'<path d="{path_at(px, py, s, "M -30,36 Q 0,24 30,36 Q 46,62 42,104 L -42,104 Q -46,62 -30,36 Z")}" fill="{CAST["cloth"]}" stroke="{INK}" stroke-width="{3*s:.1f}"/>'
    return f'<g>{torso}{svg_kid_head(px, py, s, "scared" if scared else "sleep", facing, t_sec, seed=1.1)}</g>'


def svg_gripping_hands(cx: float, edge_y: float, s: float, t_sec: float) -> str:
    """Two small hands holding the blanket edge up to the chin."""
    shake = math.sin(t_sec * 24.0) * 1.0 * s
    out = ""
    for side in (-1, 1):
        x = cx + side * 30 * s + shake
        out += svg_hand(x, edge_y, 10 * s, -side)
        out += "".join(f'<path d="M {x + i*5*s:.1f},{edge_y - 3*s:.1f} L {x + i*5*s:.1f},{edge_y + 7*s:.1f}" stroke="{INK}" stroke-width="{1.5*s:.1f}" stroke-linecap="round"/>' for i in (-1, 0, 1))
    return out


def svg_spider_entity(cx: float, floor_y: float, s: float, mode: str, tilt: float, t_sec: float) -> str:
    """Creature crawling on four long jointed limbs, head turned up to face the viewer."""
    skitter = math.sin(t_sec * 7.0)
    body_y = floor_y - 120 * s + abs(skitter) * 4 * s
    px = cx + math.sin(t_sec * 1.5) * 4 * s
    cloth, flesh = "#E6E6EA", "#F4F4F7"
    legs = ""
    for i, side in enumerate((-1, 1)):
        for j, reach in enumerate((46, 112)):
            ph = math.sin(t_sec * 7.0 + i * 2 + j * 1.6) * 7 * s
            hip = (px + side * 26 * s, body_y + 4 * s)
            knee = (px + side * (reach + 62) * s, body_y - (70 - j * 26) * s)
            foot = (px + side * (reach + 100) * s + ph, floor_y - 3 * s)
            legs += limb(f"M {hip[0]:.1f},{hip[1]:.1f} L {knee[0]:.1f},{knee[1]:.1f} L {foot[0]:.1f},{foot[1]:.1f}", 10 * s, flesh)
            legs += "".join(limb(f"M {foot[0]:.1f},{foot[1]:.1f} l {side*(6 + f*9)*s:.1f},{-14*s:.1f}", 3.2 * s, flesh) for f in range(3))
    body = (f'<ellipse cx="{px:.1f}" cy="{body_y:.1f}" rx="{54*s:.1f}" ry="{36*s:.1f}" fill="{cloth}" stroke="{INK}" stroke-width="{3*s:.1f}"/>'
            + "".join(f'<path d="M {px + x*s:.1f},{body_y - 20*s:.1f} Q {px + (x + 5)*s:.1f},{body_y:.1f} {px + x*s:.1f},{body_y + 22*s:.1f}" fill="none" stroke="{flesh}" stroke-width="{2.2*s:.1f}"/>' for x in (-26, -9, 9, 26)))
    r = 46 * s
    hx, hy = px, body_y - 78 * s
    back, front = svg_hair(hx, hy, s, CAST["adult_hair"], 46, "#101015", outline="#6A6B78")
    neck = limb(f"M {px:.1f},{body_y - 24*s:.1f} L {hx:.1f},{hy + 30*s:.1f}", 13 * s, flesh)
    face = svg_creepy_face(hx, hy, r / 40.0, CAST.get("face", CAST["creepy"][0]), t_sec)
    head = (f'<g transform="rotate({tilt + 12*skitter:.1f} {hx:.1f} {hy + r:.1f})">{back}'
            f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="{r:.1f}" fill="url(#deadSkin)" stroke="{INK}" stroke-width="{3*s:.1f}"/>{front}{face}</g>')
    return f'<g>{svg_floor_shadow(px, floor_y, 120*s)}{legs}{body}{neck}{head}</g>'


def svg_parent_or_entity(
    cx: float,
    floor_y: float,
    scale: float = 1.0,
    mode: str = "normal",
    waving: bool = False,
    pointing: bool = False,
    head_tilt_deg: float = 0.0,
    t_sec: float = 0.0,
    walking: bool = False,
    eyes_glow: bool = False,
) -> str:
    """The adult, or the thing wearing the adult's shape (clothes drained of colour, long fingers, wrong face)."""
    s = scale * CAST["adult_size"]
    wrong = mode != "normal"
    lanky = wrong and CAST.get("entity_body") == "lanky"
    stretched = wrong and CAST.get("entity_body") == "stretched"
    if wrong and CAST.get("entity_body") == "spider":
        return svg_spider_entity(cx, floor_y, s, mode, head_tilt_deg, t_sec)
    bob = abs(math.sin(t_sec * 5.2)) * 5.5 * s if walking else math.sin(t_sec * 2.4) * 2.0 * s
    stride = math.sin(t_sec * 5.2) * 15.0 * s if walking else 0.0
    px = cx + (math.sin(t_sec * 1.8) * 3.0 * s if wrong else 0.0)
    head_y = floor_y - (350 if stretched else 292) * s - bob
    sh_y = floor_y - 244 * s - bob
    waist_y = floor_y - 160 * s - bob * 0.6
    cloth = ("#E6E6EA" if lanky else "#DADAE0") if wrong else CAST["adult_cloth"]
    flesh = "#F4F4F7" if wrong else "#FFFFFF"
    man = CAST["adult"] == "man"
    outline = f'stroke="{INK}" stroke-width="{3*s:.1f}" stroke-linejoin="round"'

    legs = ""
    for side in (-1, 1):
        fx = px + side * 17 * s - side * stride
        if lanky:
            legs += limb(f"M {px + side*10*s:.1f},{waist_y:.1f} L {px + side*32*s:.1f},{floor_y - 64*s:.1f} L {fx + side*6*s:.1f},{floor_y - 5*s:.1f}", 9 * s, flesh)
        else:
            top = waist_y if man else floor_y - 70 * s
            legs += limb(f"M {px + side*13*s:.1f},{top:.1f} L {fx:.1f},{floor_y - 8*s:.1f}", (19 if man else 13) * s, "#4A4C5A" if man else flesh)
        legs += f'<ellipse cx="{fx + side*5*s:.1f}" cy="{floor_y - 5*s:.1f}" rx="{15*s:.1f}" ry="{7*s:.1f}" fill="{flesh}" {outline}/>'

    neck = limb(f"M {px:.1f},{head_y + 30*s:.1f} L {px:.1f},{sh_y + 8*s:.1f}", (9 if stretched else 11 if lanky else 17) * s, flesh)
    if lanky:
        body = (f'<path d="{path_at(px, sh_y, s, "M -26,2 Q 0,-10 26,2 L 13,50 L 19,96 L 7,84 L 0,104 L -8,85 L -20,97 L -13,50 Z")}" fill="{cloth}" {outline}/>'
                + "".join(f'<path d="{path_at(px, sh_y, s, f"M -12,{y} Q 0,{y + 7} 12,{y}")}" fill="none" stroke="{flesh}" stroke-width="{2.2*s:.1f}" stroke-linecap="round"/>' for y in (16, 28, 40)))
    elif man:
        body = (f'<path d="{path_at(px, sh_y, s, "M -38,6 Q 0,-10 38,6 Q 42,40 28,90 L -28,90 Q -42,40 -38,6 Z")}" fill="{cloth}" {outline}/>'
                f'<path d="{path_at(px, sh_y, s, "M -14,-1 L 0,20 L 14,-1 M 0,20 L 0,86 M -28,90 L 28,90")}" fill="none" {outline}/>')
    else:
        hem = floor_y - 52 * s - sh_y
        d = f"M -29,5 Q 0,-9 29,5 Q 36,40 22,{(waist_y - sh_y)/s:.1f} Q 50,{(waist_y - sh_y)/s + 40:.1f} 56,{hem/s:.1f} Q 0,{hem/s + 12:.1f} -56,{hem/s:.1f} Q -50,{(waist_y - sh_y)/s + 40:.1f} -22,{(waist_y - sh_y)/s:.1f} Q -36,40 -29,5 Z"
        body = (f'<path d="{path_at(px, sh_y, s, d)}" fill="{cloth}" {outline}/>'
                f'<path d="{path_at(px, sh_y, s, f"M -13,-1 L 0,22 L 13,-1 M -22,{(waist_y - sh_y)/s:.1f} Q 0,{(waist_y - sh_y)/s + 8:.1f} 22,{(waist_y - sh_y)/s:.1f}")}" fill="none" {outline}/>')

    arms = ""
    swing = stride * 0.7 if walking else math.sin(t_sec * 3.0) * 5.0 * s
    for side in (-1, 1):
        start = (px + side * (24 if lanky else 28) * s, sh_y + 14 * s)
        raised = side > 0 and (waving or pointing)
        if raised and waving:
            wx_, wy_ = math.sin(t_sec * 6.0) * 14 * s, math.cos(t_sec * 6.0) * 5 * s
            elbow, hand = (px + 68 * s, sh_y + 34 * s), (px + 80 * s + wx_, head_y - 2 * s + wy_)
        elif raised:
            elbow, hand = (px + 66 * s, sh_y + 18 * s), (px + 108 * s, sh_y + 2 * s + math.sin(t_sec * 3.5) * 8 * s)
        elif lanky:
            elbow, hand = (px + side * 60 * s, waist_y - 14 * s), (px + side * 62 * s + swing, floor_y - 58 * s)
        elif stretched:
            elbow, hand = (px + side * 52 * s, waist_y + 10 * s), (px + side * 46 * s + side * swing, floor_y - 62 * s)
        else:
            elbow, hand = (px + side * 48 * s, sh_y + 58 * s), (px + side * 42 * s + side * swing, waist_y + 30 * s)
        arm_d = f"M {start[0]:.1f},{start[1]:.1f} L {elbow[0]:.1f},{elbow[1]:.1f} L {hand[0]:.1f},{hand[1]:.1f}" if lanky \
            else f"M {start[0]:.1f},{start[1]:.1f} Q {elbow[0]:.1f},{elbow[1]:.1f} {hand[0]:.1f},{hand[1]:.1f}"
        arms += limb(arm_d, (8 if lanky else 15) * s, flesh if lanky else cloth)
        if wrong:  # long jointed claws
            up = -1 if raised else 1
            for f in range(4):
                spread = (f - 1.5) * 11 + math.sin(t_sec * 4.0 + f + side) * 3
                reach = (40 if lanky else 30) + (6 if f in (1, 2) else 0)
                arms += limb(f"M {hand[0]:.1f},{hand[1]:.1f} q {spread*s:.1f},{up*reach*0.55*s:.1f} {(spread*1.1 - side*5)*s:.1f},{up*reach*s:.1f}", 3.6 * s, flesh)
            arms += f'<circle cx="{hand[0]:.1f}" cy="{hand[1]:.1f}" r="{6.5*s:.1f}" fill="{flesh}" {outline}/>'
        else:
            arms += svg_hand(hand[0], hand[1], 9.5 * s, -side)

    if head_tilt_deg:
        tilt = head_tilt_deg + math.sin(t_sec * 2.2) * 3.5
    elif mode == "creepy_smile":
        tilt = -8.0 - min(14.0, t_sec * 2.2) + math.sin(t_sec * 3.0) * 2.0
    elif mode == "dark_head":
        tilt = math.sin(t_sec * 1.8) * 4.0
    else:
        tilt = math.sin(t_sec * 2.0) * 1.5

    r = 46 * s
    hair_color = "#101015" if wrong else CAST["hair"]
    back, front = svg_hair(px, head_y, s, CAST["adult_hair"], 46, hair_color, outline="#6A6B78" if wrong else INK)
    skin = {"normal": "url(#skin)", "dark_head": "url(#shadowSkin)"}.get(mode, "url(#deadSkin)")
    rim = "#C9CBD8" if mode == "dark_head" else INK
    if mode == "normal":
        face = svg_face(px, head_y, r, "smile", 0.0, t_sec, seed=0.9)
        face += svg_glasses(px, head_y + 2 * s, s * 1.2) if CAST["adult_glasses"] else ""
        if eyes_glow:  # the tell: ringed yellow eyes
            for side in (-1, 1):
                face += (f'<circle cx="{px + side*15*s:.1f}" cy="{head_y + 2*s:.1f}" r="{9.5*s:.1f}" fill="#E4E4E9" stroke="#FFE600" stroke-width="{3.4*s:.1f}" filter="url(#eyeGlow)"/>'
                         f'<circle cx="{px + side*15*s:.1f}" cy="{head_y + 2*s:.1f}" r="{3.2*s:.1f}" fill="#000"/>')
    elif mode == "dark_head":
        face = "".join(f'<circle cx="{px + side*15*s:.1f}" cy="{head_y - 2*s:.1f}" r="{4.2*s*(1 + math.sin(t_sec*5)*0.15):.1f}" fill="#FFE600" filter="url(#eyeGlow)"/>' for side in (-1, 1))
    else:
        face = svg_creepy_face(px, head_y, r / 40.0, CAST.get("face", CAST["creepy"][0]), t_sec)
    head = (f'<g transform="rotate({tilt:.1f} {px:.1f} {head_y + r:.1f})">{back}'
            f'<circle cx="{px:.1f}" cy="{head_y:.1f}" r="{r:.1f}" fill="{skin}" stroke="{rim}" stroke-width="{3*s:.1f}"/>'
            f'{front}{face}</g>')
    return f'<g>{svg_floor_shadow(px, floor_y, 66*s, t_sec)}{legs}{neck}{body}{head}{arms}</g>'


def svg_dog_silhouette(cx: float, floor_y: float, scale: float = 1.0, t_sec: float = 0.0) -> str:
    """Alert dog sitting on the bedroom floor with subtle breathing, ear twitch, and tail sway."""
    s = scale
    ear_twitch = math.sin(t_sec * 7.0) * 2.5 * s if (int(t_sec * 2) % 3 == 0) else 0.0
    breath = math.sin(t_sec * 3.8) * 1.5 * s
    return f"""
    <g>
      <path d="M {cx - 26*s:.1f},{floor_y:.1f}
               C {cx - 30*s:.1f},{floor_y - 36*s:.1f} {cx - 14*s:.1f},{floor_y - 68*s + breath:.1f} {cx + 6*s:.1f},{floor_y - 72*s + breath:.1f}
               C {cx + 22*s:.1f},{floor_y - 74*s + breath:.1f} {cx + 24*s:.1f},{floor_y - 38*s:.1f} {cx + 22*s:.1f},{floor_y:.1f} Z"
            fill="#E8E8EE"/>
      <circle cx="{cx + 12*s:.1f}" cy="{floor_y - 84*s + breath:.1f}" r="{18*s:.1f}" fill="#E8E8EE"/>
      <path d="M {cx + 24*s:.1f},{floor_y - 90*s + breath:.1f} L {cx + 42*s:.1f},{floor_y - 84*s + breath:.1f} L {cx + 24*s:.1f},{floor_y - 75*s + breath:.1f} Z" fill="#E8E8EE"/>
      <path d="M {cx + 2*s:.1f},{floor_y - 98*s + breath:.1f} L {cx + 8*s + ear_twitch:.1f},{floor_y - 118*s + breath:.1f} L {cx + 18*s:.1f},{floor_y - 98*s + breath:.1f} Z" fill="#E8E8EE"/>
      <path d="M {cx - 24*s:.1f},{floor_y - 12*s:.1f} Q {cx - 46*s:.1f},{floor_y - 26*s:.1f} {cx - 40*s:.1f},{floor_y - 44*s:.1f}" fill="none" stroke="#E8E8EE" stroke-width="{6*s:.1f}" stroke-linecap="round"/>
      <circle cx="{cx + 20*s:.1f}" cy="{floor_y - 87*s + breath:.1f}" r="{2.8*s:.1f}" fill="#0B0B0E"/>
    </g>
    """


BUBBLES: List[Tuple] = []


def svg_speech_bubble(
    cx: float,
    cy: float,
    text: str,
    is_red: bool = False,
    tail_dir: str = "down_left",
    t_sec: float = 0.0,
    delay: Optional[float] = None,
) -> str:
    """Queues a bubble; it is drawn after the camera so it always stays inside the frame."""
    BUBBLES.append((cx, cy, text, is_red, tail_dir, t_sec, delay))
    return ""


def draw_speech_bubble(
    cx: float,
    cy: float,
    text: str,
    is_red: bool = False,
    tail_dir: str = "down_left",
    t_sec: float = 0.0,
    delay: Optional[float] = None,
) -> str:
    """Animated speech bubble with subtle floating hover & red terror pulse."""
    clean = xml_escape(text)
    float_y = math.sin(t_sec * 4.2) * 4.0
    jitter_x = (math.sin(t_sec * 24.0) * 1.8) if is_red else 0.0
    bx_c = cx + jitter_x
    by_c = cy + float_y

    bw = max(210, min(680, len(text) * 18 + 64))
    bh = 68
    x1, y1 = bx_c - bw / 2, by_c - bh / 2
    x2, y2 = bx_c + bw / 2, by_c + bh / 2

    if tail_dir == "down_left":
        tail = f"M {bx_c - 24:.1f},{y2 - 2:.1f} L {bx_c - 48:.1f},{y2 + 24:.1f} L {bx_c + 2:.1f},{y2 - 2:.1f} Z"
    elif tail_dir == "down_right":
        tail = f"M {bx_c - 2:.1f},{y2 - 2:.1f} L {bx_c + 48:.1f},{y2 + 24:.1f} L {bx_c + 24:.1f},{y2 - 2:.1f} Z"
    else:
        tail = f"M {bx_c - 16:.1f},{y2 - 2:.1f} L {bx_c:.1f},{y2 + 22:.1f} L {bx_c + 16:.1f},{y2 - 2:.1f} Z"

    pop = ""
    if delay is not None:
        a = clamp((t_sec - delay) / 0.28, 0.0, 1.0)
        if a <= 0.0:
            return ""
        k = 1.0 + 2.2 * (a - 1.0) ** 3 + 1.2 * (a - 1.0) ** 2  # ease-out with overshoot
        pop = f'transform="translate({bx_c:.1f} {y2:.1f}) scale({max(0.05, k):.3f}) translate({-bx_c:.1f} {-y2:.1f})"'

    if is_red:
        return f"""
        <g {pop}>
          <ellipse cx="{bx_c:.1f}" cy="{by_c:.1f}" rx="{bw*0.65:.1f}" ry="{bh*0.95:.1f}" fill="url(#redAura)"/>
          <rect x="{x1:.1f}" y="{y1:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="16" fill="#C81919" stroke="#FF5252" stroke-width="2.5" filter="url(#softGlow)"/>
          <path d="{tail}" fill="#C81919"/>
          <text x="{bx_c:.1f}" y="{by_c + 9:.1f}" fill="#FFFFFF" font-family="DejaVu Sans, Arial, sans-serif" font-size="26" font-weight="bold" text-anchor="middle">{clean}</text>
        </g>
        """
    else:
        return f"""
        <g {pop}>
          <rect x="{x1:.1f}" y="{y1:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="16" fill="#F5F5F7" stroke="#D0D0D8" stroke-width="2"/>
          <path d="{tail}" fill="#F5F5F7"/>
          <text x="{bx_c:.1f}" y="{by_c + 9:.1f}" fill="#0D0D12" font-family="DejaVu Sans, Arial, sans-serif" font-size="26" font-weight="bold" text-anchor="middle">{clean}</text>
        </g>
        """


def svg_sound_waves(cx: float, cy: float, count: int = 3, facing_right: bool = True, color: str = "#FFFFFF", t_sec: float = 0.0) -> str:
    """Expanding animated sound wave ripples."""
    out = ""
    phase = (t_sec * 1.8) % 1.0
    for i in range(count):
        prog = (i + phase) / count
        r = 20 + prog * 68
        alpha = clamp(1.0 - prog * 0.85, 0.15, 1.0)
        if facing_right:
            out += f'<path d="M {cx + r*0.5:.1f},{cy - r*0.7:.1f} Q {cx + r*1.15:.1f},{cy:.1f} {cx + r*0.5:.1f},{cy + r*0.7:.1f}" fill="none" stroke="{color}" stroke-opacity="{alpha:.2f}" stroke-width="3.5" stroke-linecap="round"/>'
        else:
            out += f'<path d="M {cx - r*0.5:.1f},{cy - r*0.7:.1f} Q {cx - r*1.15:.1f},{cy:.1f} {cx - r*0.5:.1f},{cy + r*0.7:.1f}" fill="none" stroke="{color}" stroke-opacity="{alpha:.2f}" stroke-width="3.5" stroke-linecap="round"/>'
    return out


def svg_sconce(cx: float, cy: float, t_sec: float = 0.0) -> str:
    """Warm wall sconce with subtle organic light flicker."""
    flicker_r = 84 + math.sin(t_sec * 7.5 + cx * 0.01) * 5.0
    return f"""
    <g>
      <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{flicker_r:.1f}" fill="url(#sconceGlow)"/>
      <rect x="{cx - 10:.1f}" y="{cy - 14:.1f}" width="20" height="26" rx="4" fill="#FFE699" stroke="#AA7722" stroke-width="1.5"/>
      <rect x="{cx - 6:.1f}" y="{cy + 12:.1f}" width="12" height="5" fill="#775522"/>
    </g>
    """


def svg_bed(bed_x: float, floor_y: float, child_state: str = "head_up", t_sec: float = 0.0) -> str:
    """Properly aligned bed, pillow, head resting on pillow, and breathing blanket mound."""
    slats = ""
    for sx in range(int(bed_x + 8), int(bed_x + 32), 7):
        slats += f'<line x1="{sx}" y1="{floor_y - 210}" x2="{sx}" y2="{floor_y - 80}" stroke="#3C3E49" stroke-width="2"/>'

    head_svg = ""
    if child_state in ("lying", "head_up"):
        # Head sits cleanly ON the pillow (pillow top is floor_y - 122)
        head_y = (floor_y - 196) if child_state == "head_up" else (floor_y - 142)
        head_svg = svg_head_in_bed(
            bed_x + 96,
            head_y,
            scale=1.18,
            scared=(child_state == "head_up"),
            facing=1,
            t_sec=t_sec,
        )

    breath_mound = math.sin(t_sec * 3.0) * 3.5
    blanket_top = (floor_y - 146 + breath_mound) if child_state != "under_blanket" else (floor_y - 166 + breath_mound)
    blanket_start_x = bed_x + 114 if child_state == "lying" else bed_x + 56
    hands = svg_gripping_hands(bed_x + 108, floor_y - 118 + breath_mound, 1.15, t_sec) if child_state == "head_up" else ""
    if child_state == "head_up":
        blanket_path = (
            f"M {bed_x + 56:.1f},{floor_y - 80:.1f} C {bed_x + 52:.1f},{floor_y - 128:.1f} {bed_x + 90:.1f},{floor_y - 120 + breath_mound:.1f} {bed_x + 150:.1f},{floor_y - 124 + breath_mound:.1f} "
            f"C {bed_x + 220:.1f},{blanket_top - 20:.1f} {bed_x + 330:.1f},{blanket_top - 6:.1f} {bed_x + 412:.1f},{floor_y - 80:.1f} Z"
        )
    else:
      blanket_path = (
        f"M {blanket_start_x:.1f},{floor_y - 88:.1f} "
        f"C {blanket_start_x + 30:.1f},{blanket_top:.1f} {bed_x + 310:.1f},{blanket_top - 10:.1f} {bed_x + 412:.1f},{floor_y - 88:.1f} Z"
    )

    return f"""
    <g>
      <rect x="{bed_x:.1f}" y="{floor_y - 220:.1f}" width="36" height="220" rx="4" fill="#6B6E7C" stroke="#A4A7B6" stroke-width="2"/>
      {slats}
      <rect x="{bed_x + 36:.1f}" y="{floor_y - 88:.1f}" width="390" height="56" fill="#4A4C59" stroke="#7E8190" stroke-width="2"/>
      <rect x="{bed_x + 406:.1f}" y="{floor_y - 108:.1f}" width="24" height="108" rx="3" fill="#6B6E7C" stroke="#A4A7B6" stroke-width="2"/>
      <rect x="{bed_x + 44:.1f}" y="{floor_y - 120:.1f}" width="92" height="32" rx="14" fill="#E6E6EE" stroke="#B5B5C2" stroke-width="1.5"/>
      {head_svg}
      <path d="{blanket_path}" fill="#8B8E9E" stroke="#D5D7E0" stroke-width="3"/>
      {hands}
    </g>
    """


SHOT_SECONDS = 4.6


def shot_list(stype: str, params: Dict[str, Any]) -> List[Tuple[Optional[float], float, float]]:
    """Shots for one scene as (focus_x, focus_y, zoom); focus_x None means the wide master shot."""
    wide = (None, 0.0, 1.0)
    mode = str(params.get("mode", ""))

    # Optional per-scene subject focus. Story planners can set this once and
    # every renderer (landscape and portrait) inherits the same camera intent.
    focus = params.get("camera_focus")
    if isinstance(focus, dict):
        try:
            fx = float(focus.get("x"))
            fy = float(focus.get("y", 620.0))
            zoom = float(focus.get("zoom", 1.8))
            if all(math.isfinite(v) for v in (fx, fy, zoom)):
                return [wide, (clamp(fx, 160.0, 1760.0), clamp(fy, 100.0, 980.0), clamp(zoom, 1.0, 2.8))]
        except (TypeError, ValueError):
            pass

    if stype == "BEDROOM_WIDE":
        standing = str(params.get("child_state", "")).startswith("standing")
        face = (1375.0, 690.0, 2.0) if standing else (530.0, 735.0, 2.2)
        if params.get("door_open_entity") or params.get("red_bubbles") or params.get("white_bubble"):
            return [wide, (1360.0, 560.0, 1.6), face, (1560.0, 640.0, 1.9)]
        if params.get("red_x_window") or params.get("warm_window"):
            return [wide, (1045.0, 390.0, 2.0), face]
        if params.get("child_state") == "under_blanket":
            return [wide, (640.0, 780.0, 2.0), (1567.0, 760.0, 2.2)]
        return [wide, face, (1567.0, 700.0, 1.8)]
    if stype == "HALLWAY_3_DOORS":
        x = {"normal_parent": 1130.0, "white_mom": 1130.0, "dark_entity_left": 510.0, "dark_head_mom_left": 510.0,
             "dark_entity_waves": 580.0, "dark_head_mom_left_waves": 580.0}.get(mode, 960.0)
        if mode == "empty":
            return [wide, (445.0, 700.0, 1.7), (1475.0, 700.0, 1.7)]
        return [wide, (x, 640.0, 1.8), (x, 610.0, 2.5)]
    if stype in ("STAIRS_SCENE", "STAIRS_GOODNIGHT"):
        return [wide, (760.0, 580.0, 1.8)]
    if stype in ("DUAL_COMPARISON", "DUAL_MOM_COMPARISON"):
        return [(520.0, 575.0, 1.35), (1400.0, 575.0, 1.35), wide]
    if stype == "SPLIT_DOOR_CUTAWAY":
        if mode == "eyes_under_gap":
            return [wide, (900.0, 840.0, 2.4)]
        return [wide, (760.0, 600.0, 2.1), (1090.0, 700.0, 1.9)]
    if stype == "SPLIT_WALL_TWO_BEDS":
        return [wide, (340.0, 750.0, 2.1), (1300.0, 750.0, 2.1)]
    if stype == "FLASHBACK_TABLE":
        return [wide, (580.0, 560.0, 1.8), (1360.0, 680.0, 2.0)]
    if stype == "DOOR_GAP_CLOSEUP":
        return [wide, (900.0 + (190.0 if params.get("sliding") else 0.0), 680.0, 1.55)]
    if stype in ("KITCHEN_SCENE", "LIVING_ROOM_SCENE", "CLASSROOM_SCENE"):
        return [wide, (560.0, 600.0, 1.7), (1380.0, 700.0, 1.8)]
    if stype in ("CAR_SCENE", "HOUSE_EXTERIOR", "STREET_NIGHT"):
        return [wide, (960.0, 650.0, 1.5)]
    if stype == "BED_CLOSEUP_LISTEN":
        return [wide, (630.0, 620.0, 1.7)]
    return [wide]


def pick_shot(stype: str, params: Dict[str, Any], t_sec: float, dur: float) -> Tuple[Tuple[Optional[float], float, float], float]:
    """Returns a smoothly eased shot and a restrained zoom push.

    Existing wide-to-close establishing cuts are retained. Close-up-to-close-up
    moves ease over a short window so the camera no longer snaps between targets.
    """
    shots = shot_list(stype, params)
    count = max(2 if dur >= 6.0 else 1, int(round(dur / SHOT_SECONDS)))
    length = dur / count
    idx = min(count - 1, int((t_sec + 1e-9) / length))
    local = t_sec - idx * length
    current = shots[idx % len(shots)]

    # Interpolate only between two explicit focus shots. A None focus is the
    # authored wide master shot and should remain a deliberate editorial cut.
    transition = min(0.42, length * 0.16)
    if idx > 0 and local < transition and current[0] is not None:
        previous = shots[(idx - 1) % len(shots)]
        if previous[0] is not None:
            blend = smoothstep(0.0, transition, local)
            current = tuple(
                previous[i] + (current[i] - previous[i]) * blend
                for i in range(3)
            )

    punch = 0.05 * (1.0 - smoothstep(0.0, 0.22, local)) if idx else 0.0
    return current, 1.0 + punch + 0.07 * clamp(local / length, 0.0, 1.0)


def camera_shake(sfx: str, t_sec: float) -> Tuple[float, float]:
    """Jolts the camera on knocks and bass hits, in time with the sound effects."""
    hits = {"knock": [0.45, 1.05, 1.2], "sub_drop": [0.0], "heartbeat": [0.5, 1.7]}.get(sfx, [])
    for hit in hits:
        age = t_sec - hit
        if 0.0 <= age < 0.3:
            amp = (7.0 if sfx == "heartbeat" else 18.0) * (1.0 - age / 0.3)
            return math.sin(age * 95.0) * amp, math.cos(age * 77.0) * amp * 0.6
    return 0.0, 0.0


def portrait_view(stype: str, params: Dict[str, Any], prog: float) -> Tuple[float, float]:
    """Returns (focus center x, visible width) on the 1920px stage for the 9:16 Short."""
    def pan(a: float, b: float) -> float:
        return a + (b - a) * smoothstep(0.30, 0.75, prog)

    mode = params.get("mode", "")
    if stype == "BEDROOM_WIDE":
        if params.get("white_bubble") or params.get("door_open_entity") \
                or str(params.get("child_state", "")).startswith("standing"):
            return 1370.0, 880.0
        if params.get("red_bubbles"):
            return pan(760.0, 1330.0), 900.0
        if params.get("red_x_window"):
            return pan(720.0, 1040.0), 880.0
        return 720.0 + prog * 90, 880.0
    if stype == "HALLWAY_3_DOORS":
        if mode == "empty":
            return pan(640.0, 1280.0), 900.0
        if mode in ("normal_parent", "white_mom"):
            return 1130.0, 900.0
        if "yellow" in mode:
            return 960.0, 900.0
        return 680.0, 900.0
    if stype == "HALLWAY_2_DOORS":
        return 760.0 + prog * 360, 900.0
    if stype in ("DUAL_COMPARISON", "DUAL_MOM_COMPARISON"):
        return pan(520.0, 1400.0), 760.0
    if stype == "SPLIT_WALL_TWO_BEDS":
        return pan(470.0, 1420.0), 820.0
    return {
        "STAIRS_SCENE": (880.0, 1000.0),
        "STAIRS_GOODNIGHT": (880.0, 1150.0),
        "BED_CLOSEUP_LISTEN": (900.0, 1100.0),
        "BEDROOM_EMPTY_NIGHTSTAND": (900.0, 1000.0),
        "DOOR_GAP_CLOSEUP": (960.0, 1500.0),
        "DOOR_LOCK_CLOSEUP": (1010.0, 820.0),
        "PHONE_SCREEN": (960.0, 880.0),
        "SPLIT_DOOR_CUTAWAY": (940.0, 1120.0),
        "FLASHBACK_TABLE": (920.0, 1120.0),
    }.get(stype, (960.0, 1200.0))


def portrait_rule_card(params: Dict[str, Any], t_sec: float) -> str:
    rnum = int(params.get("rule", 1))
    lines = textwrap.wrap(str(params.get("title", "FOLLOW THE RULE")), width=17)
    left = max(0, int((t_sec - 0.2) * 32))
    body = '<rect x="390" y="560" width="300" height="86" rx="10" fill="#0D0D12" stroke="#FFFFFF" stroke-width="4"/>'
    body += f'<text x="540" y="620" fill="#FFFFFF" font-family="DejaVu Sans Mono, monospace" font-size="48" font-weight="bold" text-anchor="middle">RULE {rnum}</text>'
    for i, line in enumerate([]):
        shown = xml_escape(line[:left])
        left = max(0, left - len(line))
        body += f'<text x="540" y="{790 + i * 96}" fill="#FFFFFF" font-family="DejaVu Sans, Arial, sans-serif" font-size="72" font-weight="bold" text-anchor="middle">{shown}</text>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920"><rect width="1080" height="1920" fill="#000000"/>{body}</svg>'


def place_bubbles(scale: float, tx: float, ty: float, width: int, height: int) -> str:
    out = ""
    for i, (cx, cy, text, is_red, tail, t_sec, delay) in enumerate(BUBBLES):
        bw = max(210, min(680, len(text) * 18 + 64))
        k = min(1.3, (width - 60) / bw)
        x = clamp(tx + cx * scale, bw * k / 2 + 30, width - bw * k / 2 - 30)
        top = 330 if height > width else 130
        y = clamp(ty + cy * scale, top + i * 105, height * 0.62 + i * 105)
        out += f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.3f})">{draw_speech_bubble(0, 0, text, is_red, tail, t_sec, delay)}</g>'
    return out


OUTDOOR = ("CAR_SCENE", "HOUSE_EXTERIOR", "STREET_NIGHT")


def svg_sky() -> str:
    stars = "".join(f'<circle cx="{(i*397) % 2400 - 240}" cy="{(i*151) % 520}" r="{1.4 + (i % 3)}" fill="#CFD2E0" opacity="{0.4 + (i % 4)*0.15:.2f}"/>' for i in range(46))
    return (f'<rect x="-900" y="-900" width="3720" height="{FLOOR_Y + 900}" fill="url(#wallGrad)"/>{stars}'
            f'<circle cx="1560" cy="190" r="46" fill="#ECEEF5"/><circle cx="1578" cy="178" r="42" fill="#15161C"/>'
            f'<rect x="-900" y="{FLOOR_Y}" width="3720" height="1100" fill="#0B0B0E"/><line x1="-900" y1="{FLOOR_Y + 70}" x2="2800" y2="{FLOOR_Y + 70}" stroke="#2A2B33" stroke-width="3" stroke-dasharray="90 70"/>')


def svg_house(x: float, w: float, h: float, lit: bool, window_fig: str = "") -> str:
    top = FLOOR_Y - h
    wins = ""
    for i, wx in enumerate((x + w * 0.18, x + w * 0.62)):
        on = lit and i == 0
        wins += (f'<rect x="{wx:.0f}" y="{top + h*0.22:.0f}" width="{w*0.2:.0f}" height="{h*0.3:.0f}" fill="{"url(#warmWindowGrad)" if on else "#101116"}" stroke="#E9EAF0" stroke-width="3"/>'
                 f'<line x1="{wx + w*0.1:.0f}" y1="{top + h*0.22:.0f}" x2="{wx + w*0.1:.0f}" y2="{top + h*0.52:.0f}" stroke="#E9EAF0" stroke-width="2"/>')
        if on and window_fig:
            wins += window_fig.replace("WX", f"{wx + w*0.1:.0f}").replace("WY", f"{top + h*0.52:.0f}")
    return (f'<polygon points="{x - 30:.0f},{top:.0f} {x + w/2:.0f},{top - h*0.45:.0f} {x + w + 30:.0f},{top:.0f}" fill="#14151A" stroke="#E9EAF0" stroke-width="4" stroke-linejoin="round"/>'
            f'<rect x="{x:.0f}" y="{top:.0f}" width="{w:.0f}" height="{h:.0f}" fill="#14151A" stroke="#E9EAF0" stroke-width="4"/>{wins}'
            f'<rect x="{x + w*0.43:.0f}" y="{FLOOR_Y - h*0.42:.0f}" width="{w*0.14:.0f}" height="{h*0.42:.0f}" fill="#0C0C10" stroke="#E9EAF0" stroke-width="3"/>')


def svg_tree(x: float, s: float = 1.0) -> str:
    return (f'<rect x="{x - 12*s:.0f}" y="{FLOOR_Y - 190*s:.0f}" width="{24*s:.0f}" height="{190*s:.0f}" fill="#23242B"/>'
            f'<circle cx="{x:.0f}" cy="{FLOOR_Y - 230*s:.0f}" r="{92*s:.0f}" fill="#2C2D35"/><circle cx="{x - 60*s:.0f}" cy="{FLOOR_Y - 180*s:.0f}" r="{62*s:.0f}" fill="#2C2D35"/><circle cx="{x + 64*s:.0f}" cy="{FLOOR_Y - 190*s:.0f}" r="{66*s:.0f}" fill="#2C2D35"/>')


def svg_lamp_post(x: float, t_sec: float) -> str:
    fl = 0.8 + 0.2 * math.sin(t_sec * 9.0 + x)
    return (f'<rect x="{x - 5:.0f}" y="{FLOOR_Y - 330}" width="10" height="330" fill="#3A3B45"/><rect x="{x - 5:.0f}" y="{FLOOR_Y - 330}" width="70" height="10" fill="#3A3B45"/>'
            f'<polygon points="{x + 40:.0f},{FLOOR_Y - 318} {x + 90:.0f},{FLOOR_Y - 318} {x + 170:.0f},{FLOOR_Y} {x - 40:.0f},{FLOOR_Y}" fill="#FFC857" opacity="{0.10*fl:.2f}"/>'
            f'<ellipse cx="{x + 65:.0f}" cy="{FLOOR_Y - 316}" rx="26" ry="9" fill="#FFD777" opacity="{fl:.2f}"/>')


def svg_room(stype: str) -> str:
    if stype in OUTDOOR:
        return svg_sky()
    """Wall, floor and a few quiet props, drawn far past the frame so any camera shot stays furnished."""
    out = (f'<rect x="-900" y="-900" width="3720" height="{FLOOR_Y + 900}" fill="url(#wallGrad)"/>'
           f'<rect x="-900" y="{FLOOR_Y}" width="3720" height="1100" fill="url(#floorGrad)"/>'
           f'<rect x="-900" y="{FLOOR_Y - 20}" width="3720" height="20" fill="#14151D"/>')
    out += "".join(f'<line x1="{x}" y1="{FLOOR_Y}" x2="{960 + (x - 960) * 2.1:.0f}" y2="1500" stroke="#20212B" stroke-width="2"/>' for x in range(-480, 2500, 190))
    frame = lambda x, y: (f'<rect x="{x}" y="{y}" width="120" height="92" fill="#15161E" stroke="#62657A" stroke-width="5"/>'
                          f'<path d="M {x + 14},{y + 74} L {x + 46},{y + 38} L {x + 68},{y + 60} L {x + 86},{y + 46} L {x + 108},{y + 74}" fill="none" stroke="#62657A" stroke-width="3"/>')
    if stype == "BEDROOM_WIDE":
        out += frame(1250, 330)
        out += "".join(f'<path d="M {x},{y} Q {x - 34 if x < 1000 else x + 34},{(y + FLOOR_Y) // 2} {x},{FLOOR_Y - 250} L {x + 46},{FLOOR_Y - 250} L {x + 46},{y} Z" fill="#2B2D3B" stroke="#4B4E60" stroke-width="2"/>' for x, y in ((886, 232), (1158, 232)))
        out += (f'<path d="M 1790,{FLOOR_Y} L 1770,{FLOOR_Y - 70} L 1850,{FLOOR_Y - 70} L 1830,{FLOOR_Y} Z" fill="#2B2D3B" stroke="#62657A" stroke-width="3"/>'
                + "".join(f'<path d="M 1810,{FLOOR_Y - 70} Q {1810 + dx // 2},{FLOOR_Y - 150} {1810 + dx},{FLOOR_Y - 175 + abs(dx)}" fill="none" stroke="#62657A" stroke-width="6" stroke-linecap="round"/>' for dx in (-70, -35, 0, 38, 72)))
    elif stype in ("BED_CLOSEUP_LISTEN", "FLASHBACK_TABLE", "SPLIT_WALL_TWO_BEDS", "BEDROOM_EMPTY_NIGHTSTAND"):
        out += frame(150, 260) + frame(1620, 300)
    return out


def svg_caption_scrim(width: int, height: int, start_y: int) -> str:
    """Subtle bottom gradient keeps captions readable without hiding the scene."""
    start = max(0, min(height, start_y))
    return (
        '<defs><linearGradient id="captionSafeGradient" gradientUnits="userSpaceOnUse" '
        f'x1="0" y1="{start}" x2="0" y2="{height}">'
        '<stop offset="0" stop-color="#000000" stop-opacity="0"/>'
        '<stop offset="0.42" stop-color="#000000" stop-opacity="0.22"/>'
        '<stop offset="1" stop-color="#000000" stop-opacity="0.58"/>'
        '</linearGradient></defs>'
        f'<rect x="0" y="{start}" width="{width}" height="{height - start}" '
        'fill="url(#captionSafeGradient)" pointer-events="none"/>'
    )


def svg_room_depth(stype: str) -> str:
    """Add restrained architectural depth cues to indoor master shots."""
    if stype in OUTDOOR or stype in ("RULE_CARD", "PHONE_SCREEN", "DOOR_GAP_CLOSEUP", "DOOR_LOCK_CLOSEUP"):
        return ""
    # Low-contrast wall seams and a soft baseboard separate wall and floor
    # without competing with the characters or changing the monochrome style.
    return (
        '<g aria-label="room depth" pointer-events="none">'
        '<path d="M 120 120 V 895 M 1800 120 V 895" stroke="#343642" stroke-width="5" opacity="0.20"/>'
        '<path d="M 126 120 V 895 M 1794 120 V 895" stroke="#777987" stroke-width="2" opacity="0.08"/>'
        '<line x1="0" y1="690" x2="1920" y2="690" stroke="#343642" stroke-width="3" opacity="0.16"/>'
        '<rect x="-900" y="895" width="3720" height="18" fill="#08090D" opacity="0.28"/>'
        '</g>'
    )


def svg_ambient_dust(t_sec: float, count: int = 16) -> str:
    """Quiet, slow-moving dust motes add depth to dark indoor shots without visual clutter."""
    motes = []
    for i in range(count):
        # Irrational-looking spacing avoids a visible grid while remaining deterministic.
        base_x = (i * 317 + 83) % W
        base_y = 150 + (i * 137) % max(1, FLOOR_Y - 190)
        drift_x = math.sin(t_sec * 0.34 + i * 1.71) * (9 + i % 5)
        drift_y = math.cos(t_sec * 0.27 + i * 1.13) * (5 + i % 4)
        radius = 1.0 + (i % 3) * 0.45
        opacity = 0.055 + (i % 4) * 0.018
        motes.append(
            f'<circle cx="{base_x + drift_x:.1f}" cy="{base_y + drift_y:.1f}" '
            f'r="{radius:.1f}" fill="#D8D9E2" opacity="{opacity:.3f}"/>'
        )
    return '<g aria-label="ambient dust">' + "".join(motes) + '</g>'



def new_scene_actors(params: Dict[str, Any], t_sec: float, adult_x: float, kid_x: float, show_kid: bool = True) -> str:
    out = ""
    kind = str(params.get("adult", "normal"))
    if kind != "none":
        out += svg_parent_or_entity(adult_x, FLOOR_Y, scale=1.05, mode="normal" if kind == "normal" else kind, waving=(kind == "normal"), t_sec=t_sec, eyes_glow=bool(params.get("eyes_glow")) and t_sec > float(params.get("eyes_glow")))
    if show_kid and params.get("kid", True):
        out += svg_protagonist_standing(kid_x, FLOOR_Y, scale=0.98, scared=(kind != "normal"), facing=-1, t_sec=t_sec)
    if params.get("bubble"):
        out += svg_speech_bubble(adult_x + 60, 330, str(params["bubble"]), is_red=False, t_sec=t_sec, delay=0.5)
    if params.get("red_bubble"):
        out += svg_speech_bubble(adult_x + 60, 330, str(params["red_bubble"]), is_red=True, t_sec=t_sec, delay=0.5)
    return out


def build_scene_svg(scene: Dict[str, Any], t_sec: float, dur: float = 7.0, portrait: bool = False) -> str:
    """Builds the 1920x1080 SVG with continuous 2D animation + smooth camera motion."""
    stype = scene.get("type", "BEDROOM_WIDE")
    params = scene.get("params", {})
    prog = clamp(t_sec / max(dur, 0.1), 0.0, 1.0)

    scene_t = t_sec
    rule_intro = params.get("rule_intro")
    if rule_intro and t_sec < 1.2:
        stype = "RULE_CARD"
        params = {"rule": rule_intro.get("num", 1), "title": rule_intro.get("title", "")}
    elif rule_intro:
        # The action starts after the rule card, so its animation clock starts there too
        t_sec -= 1.2
        dur = max(0.5, dur - 1.2)
        prog = clamp(t_sec / dur, 0.0, 1.0)

    BUBBLES.clear()
    body = "" if stype in ("RULE_CARD", "PHONE_SCREEN", "DOOR_GAP_CLOSEUP", "DOOR_LOCK_CLOSEUP") else svg_room(stype)
    body += svg_room_depth(stype)
    if stype not in ("RULE_CARD", "PHONE_SCREEN", "DOOR_GAP_CLOSEUP", "DOOR_LOCK_CLOSEUP") and stype not in OUTDOOR:
        body += svg_ambient_dust(t_sec)

    # 1. Floor line
    if stype not in ("RULE_CARD", "PHONE_SCREEN", "DOOR_GAP_CLOSEUP", "DOOR_LOCK_CLOSEUP"):
        body += f'<line x1="0" y1="{FLOOR_Y}" x2="{W}" y2="{FLOOR_Y}" stroke="#8B8E9E" stroke-width="3"/>'

    # 2. Animated Scene Templates
    if stype == "HALLWAY_3_DOORS":
        body += f'<rect x="0" y="{FLOOR_Y - 16}" width="{W}" height="16" fill="#1E1F27" stroke="#4A4C59" stroke-width="1"/>'
        door_xs = [360, 875, 1390]
        sconce_xs = [220, 695, 1210, 1700]
        for sx in sconce_xs:
            body += svg_sconce(sx, 360, t_sec=t_sec)
        for dx in door_xs:
            body += f"""
            <rect x="{dx}" y="{FLOOR_Y - 370}" width="170" height="370" fill="#101216" stroke="#8C8C98" stroke-width="3"/>
            <rect x="{dx + 16}" y="{FLOOR_Y - 350}" width="138" height="150" fill="none" stroke="#4E4E58" stroke-width="2"/>
            <rect x="{dx + 16}" y="{FLOOR_Y - 180}" width="138" height="150" fill="none" stroke="#4E4E58" stroke-width="2"/>
            <circle cx="{dx + 146}" cy="{FLOOR_Y - 175}" r="6" fill="#D9A74A"/>
            <polygon points="{dx - 10},{FLOOR_Y + 2} {dx + 180},{FLOOR_Y + 2} {dx + 225},{FLOOR_Y + 60} {dx - 55},{FLOOR_Y + 60}" fill="url(#doorSpill)"/>
            """
        mode = params.get("mode", "empty")
        if mode in ("normal_parent", "white_mom"):
            walk_x = 1220 - prog * 180
            body += svg_parent_or_entity(walk_x, FLOOR_Y, scale=1.04, mode="normal", waving=False, t_sec=t_sec, walking=True, eyes_glow=bool(params.get("eyes_glow")) and t_sec > float(params.get("eyes_glow")))
        elif mode in ("dark_entity_left", "dark_head_mom_left"):
            walk_x = 460 + prog * 95
            body += svg_parent_or_entity(walk_x, FLOOR_Y, scale=0.88, mode="dark_head", t_sec=t_sec, walking=True)
        elif mode in ("dark_entity_waves", "dark_head_mom_left_waves"):
            body += svg_parent_or_entity(535, FLOOR_Y, scale=0.88, mode="dark_head", pointing=True, t_sec=t_sec)
            body += svg_sound_waves(595, FLOOR_Y - 260, count=3, facing_right=True, t_sec=t_sec)
        elif mode in ("yellow_eyed_figure", "yellow_eyed_child"):
            body += svg_protagonist_standing(960, FLOOR_Y, scale=0.78, scared=False, yellow_eyes=True, t_sec=t_sec)

        if params.get("red_bubble"):
            bx = 960 if "yellow" in mode else 640
            body += svg_speech_bubble(bx, 340, params["red_bubble"], is_red=True, tail_dir="down_left", t_sec=t_sec, delay=0.8)

    elif stype == "HALLWAY_2_DOORS":
        body += f'<rect x="0" y="{FLOOR_Y - 16}" width="{W}" height="16" fill="#1E1F27" stroke="#4A4C59" stroke-width="1"/>'
        for sx in [280, 960, 1640]:
            body += svg_sconce(sx, 360, t_sec=t_sec)
        for dx in [460, 1290]:
            body += f"""
            <rect x="{dx}" y="{FLOOR_Y - 370}" width="175" height="370" fill="#101216" stroke="#8C8C98" stroke-width="3"/>
            <circle cx="{dx + 150}" cy="{FLOOR_Y - 175}" r="6" fill="#D9A74A"/>
            <polygon points="{dx - 10},{FLOOR_Y + 2} {dx + 185},{FLOOR_Y + 2} {dx + 225},{FLOOR_Y + 60} {dx - 55},{FLOOR_Y + 60}" fill="url(#doorSpill)"/>
            """
        walk_x = 760 + prog * 360
        body += svg_parent_or_entity(walk_x, FLOOR_Y, scale=0.90, mode="dark_head", t_sec=t_sec, walking=True)
        if params.get("red_bubble"):
            body += svg_speech_bubble(walk_x, 340, params["red_bubble"], is_red=True, t_sec=t_sec, delay=0.8)

    elif stype in ("STAIRS_SCENE", "STAIRS_GOODNIGHT"):
        body += '<text x="205" y="185" fill="#8C8C96" font-family="DejaVu Sans Mono, monospace" font-size="25" font-weight="bold">NORMAL</text>'
        body += """
        <rect x="460" y="455" width="74" height="44" rx="5" fill="#141418" stroke="#7A7A85" stroke-width="2"/>
        <circle cx="482" cy="477" r="9" fill="none" stroke="#9A9AA6" stroke-width="2"/>
        <line x1="500" y1="471" x2="522" y2="471" stroke="#9A9AA6" stroke-width="2"/>
        <line x1="500" y1="483" x2="522" y2="483" stroke="#9A9AA6" stroke-width="2"/>
        """
        sx, sy = 960, FLOOR_Y
        pts = f"{sx},{sy} "
        for i in range(11):
            pts += f"{sx + i*72},{sy - (i+1)*52} {sx + (i+1)*72},{sy - (i+1)*52} "
        pts += f"{sx + 792},{sy}"
        body += f'<polygon points="{pts}" fill="#17181D" stroke="#8C8C96" stroke-width="3"/>'
        body += f'<line x1="{sx}" y1="{sy - 135}" x2="{sx + 740}" y2="{sy - 690}" stroke="#B0B0BA" stroke-width="5"/>'
        walk_x = 740 + prog * 140
        body += svg_parent_or_entity(walk_x, FLOOR_Y, scale=0.95, mode="normal", waving=True, t_sec=t_sec, walking=True)
        body += svg_speech_bubble(walk_x - 180, 420, params.get("bubble", "Night, honey!"), is_red=params.get("is_entity", False), tail_dir="down_right", t_sec=t_sec)

    elif stype == "BEDROOM_WIDE":
        if params.get("show_bookshelf"):
            body += f'<rect x="75" y="{FLOOR_Y - 400}" width="175" height="400" fill="#101216" stroke="#787884" stroke-width="3"/>'
            for sy in range(FLOOR_Y - 320, FLOOR_Y, 80):
                body += f'<line x1="75" y1="{sy}" x2="250" y2="{sy}" stroke="#787884" stroke-width="3"/>'

        nx = 290
        body += f"""
        <polygon points="{nx + 45},{FLOOR_Y - 210} {nx - 45},{FLOOR_Y} {nx + 135},{FLOOR_Y}" fill="url(#lampCone)"/>
        <rect x="{nx}" y="{FLOOR_Y - 125}" width="92" height="125" fill="#22232C" stroke="#767988" stroke-width="2.5"/>
        <line x1="{nx + 10}" y1="{FLOOR_Y - 65}" x2="{nx + 82}" y2="{FLOOR_Y - 65}" stroke="#767988" stroke-width="2"/>
        <circle cx="{nx + 46}" cy="{FLOOR_Y - 92}" r="4" fill="#D9A74A"/>
        <line x1="{nx + 46}" y1="{FLOOR_Y - 125}" x2="{nx + 46}" y2="{FLOOR_Y - 165}" stroke="#B5B5C0" stroke-width="4"/>
        <polygon points="{nx + 20},{FLOOR_Y - 165} {nx + 72},{FLOOR_Y - 165} {nx + 60},{FLOOR_Y - 208} {nx + 32},{FLOOR_Y - 208}" fill="#FFE49E" stroke="#C8963E" stroke-width="2"/>
        """

        cstate = params.get("child_state", "head_up")
        body += svg_bed(430, FLOOR_Y, child_state=cstate, t_sec=t_sec)

        # Animated Wall Clock minute hand
        ang = -90 + t_sec * 6.0
        mx = 640 + math.cos(math.radians(ang)) * 22
        my = 300 + math.sin(math.radians(ang)) * 22
        body += f"""
        <circle cx="640" cy="300" r="36" fill="#101216" stroke="#9A9AA6" stroke-width="3"/>
        <line x1="640" y1="300" x2="{mx:.1f}" y2="{my:.1f}" stroke="#E0E0E8" stroke-width="3" stroke-linecap="round"/>
        <line x1="640" y1="300" x2="658" y2="306" stroke="#E0E0E8" stroke-width="2.5" stroke-linecap="round"/>
        """

        wx, wy, ww, wh = 930, 250, 230, 260
        wfill = "url(#warmWindowGrad)" if params.get("warm_window") else "#0D1524"
        body += f"""
        <rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" fill="{wfill}" stroke="#8E8E9A" stroke-width="3"/>
        <line x1="{wx + ww/2}" y1="{wy}" x2="{wx + ww/2}" y2="{wy + wh}" stroke="#8E8E9A" stroke-width="3"/>
        <line x1="{wx}" y1="{wy + wh/2}" x2="{wx + ww}" y2="{wy + wh/2}" stroke="#8E8E9A" stroke-width="3"/>
        """
        if not params.get("warm_window"):
            body += f'<circle cx="{wx + 170}" cy="{wy + 58}" r="22" fill="#DCE8FF"/><circle cx="{wx + 180}" cy="{wy + 52}" r="20" fill="#0D1524"/>'
        if params.get("red_x_window"):
            body += f"""
            <line x1="{wx - 15}" y1="{wy - 15}" x2="{wx + ww + 15}" y2="{wy + wh + 15}" stroke="#E61919" stroke-width="10" filter="url(#softGlow)"/>
            <line x1="{wx + ww + 15}" y1="{wy - 15}" x2="{wx - 15}" y2="{wy + wh + 15}" stroke="#E61919" stroke-width="10" filter="url(#softGlow)"/>
            """

        dx, dw, dh = 1470, 195, 420
        knob_jiggle = (math.sin(t_sec * 32.0) * 3.0) if params.get("red_bubbles") else 0.0
        foot_shift = math.sin(t_sec * 2.2) * 8.0
        body += f"""
        <rect x="{dx}" y="{FLOOR_Y - dh}" width="{dw}" height="{dh}" fill="#12141A" stroke="#A0A0AC" stroke-width="3.5"/>
        <rect x="{dx + 22}" y="{FLOOR_Y - dh + 26}" width="{dw - 44}" height="165" fill="none" stroke="#52525E" stroke-width="2"/>
        <rect x="{dx + 22}" y="{FLOOR_Y - 195}" width="{dw - 44}" height="165" fill="none" stroke="#52525E" stroke-width="2"/>
        <circle cx="{dx + 28 + knob_jiggle:.1f}" cy="{FLOOR_Y - 195:.1f}" r="7" fill="#E6B84D"/>
        <polygon points="{dx},{FLOOR_Y - 6} {dx + dw},{FLOOR_Y - 6} {dx + dw + 65},{FLOOR_Y + 68} {dx - 65},{FLOOR_Y + 68}" fill="url(#doorSpill)"/>
        <rect x="{dx + 48 + foot_shift:.1f}" y="{FLOOR_Y - 5}" width="28" height="7" fill="#08080A"/>
        <rect x="{dx + 108 + foot_shift:.1f}" y="{FLOOR_Y - 5}" width="28" height="7" fill="#08080A"/>
        """

        if params.get("door_open_entity") or params.get("door_open_mom"):
            swing = smoothstep(0.3, 1.5, t_sec)
            body += f'<rect x="{dx + 4}" y="{FLOOR_Y - dh + 4}" width="{dw - 8}" height="{dh - 8}" fill="#1C1408"/>'
            body += f'<g opacity="{smoothstep(0.7, 1.7, t_sec):.2f}">{svg_parent_or_entity(dx + 104, FLOOR_Y, scale=0.88, mode="normal", waving=t_sec > 1.8, t_sec=t_sec, eyes_glow=t_sec > 2.6)}</g>'
            leaf = (dw - 8) * (1.0 - 0.86 * swing)
            body += f'<polygon points="{dx + 4},{FLOOR_Y - dh + 4} {dx + 4 + leaf:.1f},{FLOOR_Y - dh + 4 + 20*swing:.1f} {dx + 4 + leaf:.1f},{FLOOR_Y - 4 + 12*swing:.1f} {dx + 4},{FLOOR_Y - 4}" fill="#12141A" stroke="#A0A0AC" stroke-width="3"/>'

        if cstate in ("standing_door", "standing_door_sad"):
            step_in = smoothstep(0.0, 1.8, t_sec)
            kid_x = 960 + (dx - 95 - 960) * step_in
            body += svg_protagonist_standing(kid_x, FLOOR_Y, scale=1.2, scared=(cstate == "standing_door"), sad=(cstate == "standing_door_sad"), facing=1, t_sec=t_sec, walking=step_in < 0.98)

        if params.get("has_dog"):
            body += svg_dog_silhouette(1180, FLOOR_Y, scale=0.88, t_sec=t_sec)

        for idx, rb in enumerate(params.get("red_bubbles", [])):
            body += svg_speech_bubble(dx - 85, 360 + idx * 105, rb, is_red=True, tail_dir="down_right", t_sec=t_sec, delay=0.5 + idx * 1.1)
            body += svg_sound_waves(dx - 15, FLOOR_Y - 230, count=3, facing_right=False, t_sec=t_sec)

        if params.get("white_bubble"):
            body += svg_speech_bubble(dx - 110, 360, params["white_bubble"], is_red=False, tail_dir="down_right", t_sec=t_sec, delay=1.0)

    elif stype == "BEDROOM_EMPTY_NIGHTSTAND":
        nx = 560
        pulse_op = 0.65 + math.sin(t_sec * 5.0) * 0.30
        body += f"""
        <polygon points="{nx + 60},{FLOOR_Y - 260} {nx - 70},{FLOOR_Y} {nx + 190},{FLOOR_Y}" fill="url(#lampCone)"/>
        <rect x="{nx}" y="{FLOOR_Y - 165}" width="120" height="165" fill="#22232C" stroke="#767988" stroke-width="3"/>
        <polygon points="{nx + 25},{FLOOR_Y - 210} {nx + 95},{FLOOR_Y - 210} {nx + 80},{FLOOR_Y - 265} {nx + 40},{FLOOR_Y - 265}" fill="#FFE49E" stroke="#C8963E" stroke-width="2"/>
        <rect x="{nx + 165}" y="{FLOOR_Y - 172}" width="36" height="10" rx="3" fill="#66B2FF" opacity="{pulse_op:.2f}" filter="url(#softGlow)"/>
        """
        body += svg_bed(900, FLOOR_Y, child_state="under_blanket", t_sec=t_sec)

    elif stype == "BED_CLOSEUP_LISTEN":
        bx = 420
        body += f'<rect x="{bx}" y="250" width="58" height="645" rx="6" fill="#6B6E7C" stroke="#A4A7B6" stroke-width="3"/>'
        for sx in range(bx + 12, bx + 50, 10):
            body += f'<line x1="{sx}" y1="270" x2="{sx}" y2="740" stroke="#3C3E49" stroke-width="3"/>'
        body += f"""
        <rect x="{bx + 58}" y="720" width="900" height="125" fill="#4A4C59" stroke="#7E8190" stroke-width="3"/>
        <rect x="{bx + 82}" y="650" width="210" height="70" rx="26" fill="#E6E6EE" stroke="#B5B5C2" stroke-width="2"/>
        """
        body += svg_head_in_bed(bx + 210, 570, scale=1.85, scared=True, facing=1, t_sec=t_sec)
        breath_m = math.sin(t_sec * 3.5) * 6.0
        body += f'<path d="M {bx + 245},720 C {bx + 320},{555 + breath_m:.1f} {bx + 680},{545 + breath_m:.1f} {bx + 920},720 Z" fill="#8B8E9E" stroke="#D5D7E0" stroke-width="3.5"/>'
        body += svg_gripping_hands(bx + 245, 718, 1.9, t_sec)
        body += svg_sound_waves(1360, 510, count=4, facing_right=False, t_sec=t_sec)
        sub = xml_escape(params.get("sub_text", "-JUST LISTEN.-"))
        body += f'<text x="{W/2 - 60}" y="800" fill="#B8B8C4" font-family="DejaVu Sans, Arial, sans-serif" font-size="27" font-weight="bold" text-anchor="middle">{sub}</text>'

    elif stype in ("DUAL_COMPARISON", "DUAL_MOM_COMPARISON"):
        body += f'<line x1="{W/2}" y1="120" x2="{W/2}" y2="{FLOOR_Y}" stroke="#454552" stroke-width="3"/>'
        body += svg_parent_or_entity(520, FLOOR_Y, scale=1.18, mode="normal", waving=True, t_sec=t_sec)
        body += svg_speech_bubble(520, 260, params.get("normal_text", "Goodnight"), is_red=False, tail_dir="down_left", t_sec=t_sec, delay=0.3)
        body += svg_parent_or_entity(1400, FLOOR_Y, scale=1.18, mode="creepy_smile", waving=False, t_sec=t_sec)
        body += svg_speech_bubble(1400, 260, params.get("entity_text", "Goodnight"), is_red=True, tail_dir="down_left", t_sec=t_sec, delay=dur * 0.4)

    elif stype == "RULE_CARD":
        rnum = int(params.get("rule", 1))
        full_title = str(params.get("title", "FOLLOW THE RULE"))
        rtitle = ""  # the narration says the title; the card shows only the rule number
        pulse_sc = 1.0 + math.sin(t_sec * 6.0) * 0.04
        body += f"""
        <rect x="{W/2 - 115}" y="375" width="230" height="58" rx="8" fill="#0D0D12" stroke="#FFFFFF" stroke-width="3"/>
        <text x="{W/2}" y="414" fill="#FFFFFF" font-family="DejaVu Sans Mono, monospace" font-size="32" font-weight="bold" text-anchor="middle">RULE {rnum}</text>
        <text x="{W/2}" y="475" fill="#FFFFFF" font-family="DejaVu Sans, Arial, sans-serif" font-size="56" font-weight="bold" text-anchor="middle">{rtitle}</text>
        """
        start_x = W // 2 - (7 * 64 + 6 * 18) // 2
        for i in range(1, 8):
            bx = start_x + (i - 1) * 82
            by = 540
            if i < rnum or (i == rnum and int(t_sec * 6) % 2 == 0):
                body += f'<rect x="{bx}" y="{by}" width="64" height="64" rx="6" fill="#FFFFFF" stroke="#FFFFFF" stroke-width="2.5"/>'
                body += f'<text x="{bx + 32}" y="{by + 43}" fill="#000000" font-family="DejaVu Sans Mono, monospace" font-size="30" font-weight="bold" text-anchor="middle">{i}</text>'
            else:
                body += f'<rect x="{bx}" y="{by}" width="64" height="64" rx="6" fill="none" stroke="#5A5A66" stroke-width="2.5"/>'
                body += f'<text x="{bx + 32}" y="{by + 43}" fill="#6A6A76" font-family="DejaVu Sans Mono, monospace" font-size="30" font-weight="bold" text-anchor="middle">{i}</text>'

    elif stype == "DOOR_GAP_CLOSEUP":
        gap_y = 660
        body += f"""
        <rect x="260" y="130" width="1400" height="{gap_y - 130}" fill="#14161D" stroke="#9A9AA8" stroke-width="4"/>
        <rect x="330" y="180" width="580" height="400" fill="none" stroke="#4E505C" stroke-width="3"/>
        <rect x="1010" y="180" width="580" height="400" fill="none" stroke="#4E505C" stroke-width="3"/>
        <polygon points="260,{gap_y} 1660,{gap_y} 1860,910 60,910" fill="url(#doorSpill)"/>
        <rect x="260" y="{gap_y - 8}" width="1400" height="18" fill="#FFE28A" filter="url(#softGlow)"/>
        """
        shift = int(prog * 380) if params.get("sliding") else int(math.sin(t_sec * 2.5) * 14)
        f1, f2 = 740 + shift, 1020 + shift
        body += f"""
        <ellipse cx="{f1}" cy="{gap_y + 10}" rx="68" ry="18" fill="#050507"/>
        <ellipse cx="{f2}" cy="{gap_y + 10}" rx="68" ry="18" fill="#050507"/>
        <polygon points="{f1 - 55},{gap_y + 14} {f1 + 55},{gap_y + 14} {f1 + 120},910 {f1 - 120},910" fill="#050507" opacity="0.88"/>
        <polygon points="{f2 - 55},{gap_y + 14} {f2 + 55},{gap_y + 14} {f2 + 120},910 {f2 - 120},910" fill="#050507" opacity="0.88"/>
        """
        if params.get("sliding"):
            for ax in [520, 620, 720]:
                body += f'<path d="M {ax},{gap_y + 65} L {ax + 55},{gap_y + 65} L {ax + 40},{gap_y + 52} M {ax + 55},{gap_y + 65} L {ax + 40},{gap_y + 78}" fill="none" stroke="#FFE28A" stroke-width="3.5" stroke-linecap="round"/>'

    elif stype == "SPLIT_DOOR_CUTAWAY":
        wx = W // 2
        body += f"""
        <rect x="{wx - 18}" y="110" width="36" height="{FLOOR_Y - 110}" fill="#22242C" stroke="#FFFFFF" stroke-width="3"/>
        <circle cx="{wx - 34}" cy="{FLOOR_Y - 210}" r="9" fill="#E6B84D"/>
        <circle cx="{wx + 34}" cy="{FLOOR_Y - 210}" r="9" fill="#E6B84D"/>
        """
        mode = params.get("mode", "entity_standing")
        if mode == "eyes_under_gap":
            creep_dx = prog * 36.0
            gaze_y = FLOOR_Y - 12 - math.sin(t_sec * 3.0) * 18.0
            hx = wx - 105 + creep_dx
            body += limb(f"M {hx - 235:.1f},{FLOOR_Y - 8} L {hx - 190:.1f},{FLOOR_Y - 92} Q {hx - 100:.1f},{FLOOR_Y - 118} {hx - 40:.1f},{FLOOR_Y - 66}", 38, "#555866")
            body += limb(f"M {hx - 70:.1f},{FLOOR_Y - 70} L {hx - 20:.1f},{FLOOR_Y - 8} l 62,0", 11, "#8D8F9B")
            body += f'<circle cx="{hx:.1f}" cy="{FLOOR_Y - 55}" r="52" fill="url(#deadSkin)" stroke="{INK}" stroke-width="3"/>'
            body += svg_creepy_face(hx, FLOOR_Y - 55, 1.3, CAST.get("face", CAST["creepy"][0]), t_sec)
            body += f'<line x1="{hx + 55:.1f}" y1="{FLOOR_Y - 55}" x2="{wx + 260:.1f}" y2="{gaze_y:.1f}" stroke="#FFE600" stroke-width="2.5" stroke-dasharray="10,8"/>'
            body += svg_bed(wx + 220, FLOOR_Y, child_state="under_blanket", t_sec=t_sec)
        elif mode == "entity_standing":
            body += svg_parent_or_entity(wx - 230 + prog * 35, FLOOR_Y, scale=1.08, mode="creepy_smile", t_sec=t_sec)
            if params.get("red_bubble"):
                body += svg_speech_bubble(wx - 260, 290, params["red_bubble"], is_red=True, tail_dir="down_right", t_sec=t_sec, delay=0.8)
            body += svg_bed(wx + 220, FLOOR_Y, child_state="under_blanket", t_sec=t_sec)
        else:
            body += svg_parent_or_entity(wx - 135, FLOOR_Y, scale=1.08, mode="creepy_smile", head_tilt_deg=14.0, t_sec=t_sec)
            body += svg_protagonist_standing(wx + 125, FLOOR_Y, scale=1.2, scared=True, facing=-1, t_sec=t_sec)

    elif stype == "DOOR_LOCK_CLOSEUP":
        # Animated deadbolt rotation from -32 deg (unlocked) to 0 deg (locked)
        turn_prog = smoothstep(0.15, 0.65, prog)
        lock_deg = -32.0 * (1.0 - turn_prog)
        hand_dx = (1.0 - smoothstep(0.0, 0.35, prog)) * 45.0
        hand_dy = (1.0 - smoothstep(0.0, 0.35, prog)) * 25.0
        body += f"""
        <line x1="680" y1="90" x2="680" y2="900" stroke="#8E8E9A" stroke-width="4"/>
        <line x1="1240" y1="90" x2="1240" y2="900" stroke="#8E8E9A" stroke-width="4"/>
        <rect x="810" y="250" width="300" height="440" rx="22" fill="#181A22" stroke="#B0B0BC" stroke-width="4"/>
        <circle cx="960" cy="380" r="68" fill="#252834" stroke="#FFFFFF" stroke-width="4"/>
        <rect x="915" y="362" width="90" height="36" rx="10" fill="#E6B84D" stroke="#FFFFFF" stroke-width="3" transform="rotate({lock_deg:.1f} 960 380)"/>
        <circle cx="960" cy="565" r="56" fill="#2A2D3A" stroke="#C8C8D4" stroke-width="4"/>
        <g transform="translate({hand_dx:.1f} {hand_dy:.1f})">
          <path d="M 1480,690 L 1125,455 L 1065,535 L 1410,775 Z" fill="#F5F5F7"/>
          <ellipse cx="1075" cy="462" rx="56" ry="48" fill="#F5F5F7"/>
          <rect x="975" y="388" width="84" height="22" rx="11" fill="#F5F5F7" stroke="#181A22" stroke-width="2"/>
          <rect x="968" y="414" width="90" height="22" rx="11" fill="#F5F5F7" stroke="#181A22" stroke-width="2"/>
          <rect x="978" y="440" width="82" height="22" rx="11" fill="#F5F5F7" stroke="#181A22" stroke-width="2"/>
          <rect x="994" y="466" width="68" height="20" rx="10" fill="#F5F5F7" stroke="#181A22" stroke-width="2"/>
          <path d="M 1050,415 Q 1020,365 1055,348 Q 1090,355 1095,415 Z" fill="#F5F5F7" stroke="#181A22" stroke-width="2"/>
        </g>
        """
        if params.get("red_text"):
            rt = xml_escape(params["red_text"])
            body += f'<text x="960" y="205" fill="#FF2B2B" font-family="DejaVu Sans, Arial, sans-serif" font-size="52" font-weight="bold" text-anchor="middle" filter="url(#softGlow)">{rt}</text>'

    elif stype == "PHONE_SCREEN":
        px, py, pw, ph = 690, 120, 540, 740
        buzz_x = (math.sin(t_sec * 38.0) * 3.5) if t_sec < 1.6 else 0.0
        slide_y = (1.0 - smoothstep(0.05, 0.35, prog)) * 45.0
        sender = xml_escape(params.get("sender", "Mom"))
        msg_lines = textwrap.wrap(str(params.get("msg", "Are you awake?")), width=23)[:4] or [""]
        bubble_h = 56 + 38 * len(msg_lines)
        msg_svg = "".join(
            f'<text x="{px + 72}" y="{py + 330 + i * 38}" fill="#FFFFFF" font-family="DejaVu Sans, Arial, sans-serif" font-size="27" font-weight="bold">{xml_escape(line)}</text>'
            for i, line in enumerate(msg_lines)
        )
        tm = xml_escape(params.get("time", "2:14 AM"))
        body += f"""
        <g transform="translate({buzz_x:.1f} 0)">
          <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="48" fill="#0B0C10" stroke="#B8B8C6" stroke-width="5"/>
          <rect x="{px + 185}" y="{py + 22}" width="170" height="22" rx="11" fill="#1C1D24"/>
          <circle cx="{px + pw/2}" cy="{py + 125}" r="42" fill="#2A2D38" stroke="#787888" stroke-width="2"/>
          <text x="{px + pw/2}" y="{py + 138}" fill="#FFFFFF" font-family="DejaVu Sans, Arial, sans-serif" font-size="32" font-weight="bold" text-anchor="middle">{sender[:1]}</text>
          <text x="{px + pw/2}" y="{py + 205}" fill="#FFFFFF" font-family="DejaVu Sans, Arial, sans-serif" font-size="28" font-weight="bold" text-anchor="middle">{sender}</text>
          <g transform="translate(0 {slide_y:.1f})">
            <rect x="{px + 42}" y="{py + 275}" width="456" height="{bubble_h}" rx="24" fill="#232630"/>
            {msg_svg}
            <text x="{px + 52}" y="{py + 275 + bubble_h + 35}" fill="#828594" font-family="DejaVu Sans, Arial, sans-serif" font-size="21">{tm} · Delivered</text>
          </g>
        </g>
        """
        if params.get("sub_green"):
            sg = xml_escape(params["sub_green"])
            body += f'<text x="{W/2}" y="905" fill="#3CE66E" font-family="DejaVu Sans Mono, monospace" font-size="27" font-weight="bold" text-anchor="middle">{sg}</text>'

    elif stype == "SPLIT_WALL_TWO_BEDS":
        wx = W // 2
        body += f'<rect x="{wx - 16}" y="110" width="32" height="{FLOOR_Y - 110}" fill="#22242C" stroke="#FFFFFF" stroke-width="3"/>'
        body += svg_bed(230, FLOOR_Y, child_state="lying", t_sec=t_sec)
        body += svg_bed(wx + 230, FLOOR_Y, child_state="head_up", t_sec=t_sec)

    elif stype == "FLASHBACK_TABLE":
        body += '<text x="1580" y="155" fill="#8C8C96" font-family="DejaVu Sans Mono, monospace" font-size="26" font-weight="bold">EARLIER</text>'
        body += f"""
        <rect x="650" y="{FLOOR_Y - 155}" width="620" height="22" rx="4" fill="#6B6E7C" stroke="#A4A7B6" stroke-width="2"/>
        <rect x="700" y="{FLOOR_Y - 133}" width="22" height="133" fill="#6B6E7C"/>
        <rect x="1200" y="{FLOOR_Y - 133}" width="22" height="133" fill="#6B6E7C"/>
        """
        body += svg_parent_or_entity(530, FLOOR_Y, scale=0.95, mode="normal", waving=True, t_sec=t_sec)
        body += svg_protagonist_standing(1360, FLOOR_Y, scale=1.1, scared=False, facing=-1, t_sec=t_sec)
        body += svg_speech_bubble(680, 390, params.get("bubble", "You were talking in your sleep!"), is_red=False, tail_dir="down_left", t_sec=t_sec)


    elif stype == "KITCHEN_SCENE":
        body += (f'<rect x="900" y="{FLOOR_Y - 420}" width="170" height="420" rx="10" fill="#22232B" stroke="#E9EAF0" stroke-width="3"/>'
                 f'<line x1="900" y1="{FLOOR_Y - 250}" x2="1070" y2="{FLOOR_Y - 250}" stroke="#E9EAF0" stroke-width="3"/>'
                 f'<rect x="1090" y="{FLOOR_Y - 190}" width="640" height="190" fill="#1A1B22" stroke="#E9EAF0" stroke-width="3"/>'
                 f'<rect x="1100" y="{FLOOR_Y - 210}" width="620" height="22" fill="#2A2B34" stroke="#E9EAF0" stroke-width="2"/>'
                 '<rect x="1090" y="150" width="190" height="130" fill="#101116" stroke="#E9EAF0" stroke-width="3"/><rect x="1300" y="150" width="190" height="130" fill="#101116" stroke="#E9EAF0" stroke-width="3"/><rect x="1510" y="150" width="190" height="130" fill="#101116" stroke="#E9EAF0" stroke-width="3"/>'
                 '<rect x="120" y="230" width="220" height="260" fill="url(#warmWindowGrad)" stroke="#E9EAF0" stroke-width="4"/><circle cx="230" cy="360" r="38" fill="#FFE9A8"/>'
                 f'<rect x="440" y="{FLOOR_Y - 250}" width="400" height="20" rx="4" fill="#2A2B34" stroke="#E9EAF0" stroke-width="3"/><rect x="460" y="{FLOOR_Y - 230}" width="16" height="230" fill="#2A2B34"/><rect x="804" y="{FLOOR_Y - 230}" width="16" height="230" fill="#2A2B34"/>'
                 '<circle cx="1480" cy="420" r="34" fill="#101116" stroke="#E9EAF0" stroke-width="3"/><line x1="1480" y1="420" x2="1480" y2="398" stroke="#E9EAF0" stroke-width="3"/><line x1="1480" y1="420" x2="1497" y2="428" stroke="#E9EAF0" stroke-width="3"/>')
        body += new_scene_actors(params, t_sec, 640, 1230)

    elif stype == "LIVING_ROOM_SCENE":
        glow = 0.6 + 0.25 * math.sin(t_sec * 11.0)
        body += (f'<rect x="1120" y="{FLOOR_Y - 330}" width="520" height="290" rx="8" fill="#0D0E12" stroke="#E9EAF0" stroke-width="4"/>'
                 f'<rect x="1136" y="{FLOOR_Y - 314}" width="488" height="258" fill="#8FA0C0" opacity="{0.16*glow:.2f}"/>'
                 f'<rect x="1090" y="{FLOOR_Y - 40}" width="580" height="40" fill="#1A1B22" stroke="#E9EAF0" stroke-width="3"/>'
                 f'<rect x="150" y="{FLOOR_Y - 200}" width="520" height="200" rx="26" fill="#2A2B34" stroke="#E9EAF0" stroke-width="3"/>'
                 f'<rect x="150" y="{FLOOR_Y - 290}" width="520" height="110" rx="22" fill="#32333D" stroke="#E9EAF0" stroke-width="3"/>'
                 f'<rect x="760" y="{FLOOR_Y - 230}" width="14" height="230" fill="#3A3B45"/><polygon points="715,{FLOOR_Y - 230} 820,{FLOOR_Y - 230} 800,{FLOOR_Y - 300} 735,{FLOOR_Y - 300}" fill="#FFE49E" stroke="#C8963E" stroke-width="2"/>'
                 '<rect x="860" y="200" width="150" height="110" fill="#14151A" stroke="#E9EAF0" stroke-width="4"/>')
        body += new_scene_actors(params, t_sec, 900, 1480)

    elif stype == "CLASSROOM_SCENE":
        body += ('<rect x="160" y="150" width="760" height="330" fill="#101A14" stroke="#E9EAF0" stroke-width="6"/>'
                 '<text x="540" y="340" fill="#E9EAF0" font-family="DejaVu Sans Mono, monospace" font-size="44" font-weight="bold" text-anchor="middle">WELCOME BACK</text>'
                 '<circle cx="1500" cy="250" r="44" fill="#14151A" stroke="#E9EAF0" stroke-width="4"/><line x1="1500" y1="250" x2="1500" y2="218" stroke="#E9EAF0" stroke-width="3"/><line x1="1500" y1="250" x2="1524" y2="262" stroke="#E9EAF0" stroke-width="3"/>')
        for i, dx in enumerate((980, 1230, 1480)):
            body += (f'<rect x="{dx}" y="{FLOOR_Y - 130}" width="170" height="14" fill="#2A2B34" stroke="#E9EAF0" stroke-width="2"/><rect x="{dx + 14}" y="{FLOOR_Y - 116}" width="10" height="116" fill="#2A2B34"/><rect x="{dx + 146}" y="{FLOOR_Y - 116}" width="10" height="116" fill="#2A2B34"/>')
            if i < 2 or params.get("adult", "normal") == "normal":
                body += svg_protagonist_standing(dx + 85, FLOOR_Y - 80, scale=0.55, scared=False, facing=-1, t_sec=t_sec + i)
        kind = str(params.get("adult", "normal"))
        body += svg_parent_or_entity(560, FLOOR_Y, scale=1.05, mode="normal" if kind == "normal" else kind, waving=(kind == "normal"), t_sec=t_sec)
        for key, red in (("bubble", False), ("red_bubble", True)):
            if params.get(key):
                body += svg_speech_bubble(640, 330, str(params[key]), is_red=red, t_sec=t_sec, delay=0.5)

    elif stype == "CAR_SCENE":
        mode = str(params.get("mode", "normal"))
        roll = math.sin(t_sec * 2.0) * 3
        cx0 = 520 + (smoothstep(0.0, 1.0, prog) * 90 if mode != "empty" else 0)
        beam = f'<polygon points="{cx0 + 760},{FLOOR_Y - 70} {cx0 + 1400},{FLOOR_Y - 190} {cx0 + 1400},{FLOOR_Y + 40}" fill="#FFE49E" opacity="0.16"/>'
        passengers = ""
        if mode == "normal":
            passengers = "".join(svg_kid_head(cx0 + x, FLOOR_Y - 198 + roll, 0.55, "calm", 1, t_sec, seed=i) for i, x in enumerate((250, 345)))
        elif mode == "entity_inside":
            passengers = svg_kid_head(cx0 + 250, FLOOR_Y - 198, 0.55, "scared", 1, t_sec) + svg_creepy_face(cx0 + 360, FLOOR_Y - 198, 0.8, CAST.get("face", CAST["creepy"][0]), t_sec)
        body += beam + (f'<g transform="translate(0 {roll:.1f})"><rect x="{cx0}" y="{FLOOR_Y - 150}" width="780" height="95" rx="26" fill="#F1F2F6" stroke="{INK}" stroke-width="4"/>'
                        f'<path d="M {cx0 + 190},{FLOOR_Y - 150} L {cx0 + 260},{FLOOR_Y - 235} L {cx0 + 520},{FLOOR_Y - 235} L {cx0 + 610},{FLOOR_Y - 150} Z" fill="#F1F2F6" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
                        f'<path d="M {cx0 + 215},{FLOOR_Y - 156} L {cx0 + 272},{FLOOR_Y - 222} L {cx0 + 500},{FLOOR_Y - 222} L {cx0 + 572},{FLOOR_Y - 156} Z" fill="#161820"/>'
                        f'{passengers}<rect x="{cx0 + 740}" y="{FLOOR_Y - 120}" width="40" height="22" rx="6" fill="#FFE49E"/></g>')
        for wx in (cx0 + 150, cx0 + 620):
            body += f'<circle cx="{wx}" cy="{FLOOR_Y - 52}" r="52" fill="#14151A" stroke="#E9EAF0" stroke-width="4"/><circle cx="{wx}" cy="{FLOOR_Y - 52}" r="22" fill="#A9ABB8"/>'
        body += svg_house(1500, 360, 280, True)
        if params.get("bubble"):
            body += svg_speech_bubble(cx0 + 380, 420, str(params["bubble"]), is_red=(mode == "entity_inside"), t_sec=t_sec, delay=0.6)

    elif stype == "HOUSE_EXTERIOR":
        mode = str(params.get("mode", "quiet"))
        fig = ""
        body += svg_tree(340, 1.3) + svg_house(760, 560, 360, mode != "quiet", fig) + svg_tree(1760, 1.0) + svg_lamp_post(1500, t_sec)
        if mode == "figure_in_window":
            sway = math.sin(t_sec * 1.2) * 14
            body += svg_parent_or_entity(1180 + sway, FLOOR_Y + 40, scale=0.78, mode="creepy_smile", t_sec=t_sec)
        if params.get("bubble"):
            body += svg_speech_bubble(1000, 250, str(params["bubble"]), is_red=True, t_sec=t_sec, delay=0.6)

    elif stype == "STREET_NIGHT":
        mode = str(params.get("mode", "quiet"))
        body += svg_house(120, 420, 250, False) + svg_house(1380, 420, 250, True) + svg_tree(740, 0.9) + svg_lamp_post(620, t_sec) + svg_lamp_post(1250, t_sec)
        if mode == "figure_far":
            body += svg_parent_or_entity(1010, FLOOR_Y + 40, scale=0.55, mode="dark_head", t_sec=t_sec)
        elif mode == "figure_near":
            body += svg_parent_or_entity(960 - prog * 60, FLOOR_Y + 60, scale=0.95 + prog * 0.35, mode="creepy_smile", t_sec=t_sec, walking=True)
        if params.get("bubble"):
            body += svg_speech_bubble(960, 280, str(params["bubble"]), is_red=True, t_sec=t_sec, delay=0.6)

    if portrait and stype == "RULE_CARD":
        return portrait_rule_card(params, t_sec)

    (focus_x, focus_y, zoom), push = pick_shot(stype, params, t_sec, dur)
    shake_x, shake_y = camera_shake(str(scene.get("sfx", "")), scene_t)
    closeup = stype in ("PHONE_SCREEN", "DOOR_GAP_CLOSEUP", "DOOR_LOCK_CLOSEUP", "RULE_CARD")

    if portrait:
        if focus_x is None:
            cx, view_w = portrait_view(stype, params, prog)
            scale = (1080.0 / view_w) * push
            ty = 900.0 - H / 2.0 * scale if closeup else 1260.0 - FLOOR_Y * scale
        else:
            cx = focus_x
            scale = (1080.0 / 900.0) * max(1.0, zoom * 0.78) * push
            ty = 900.0 - focus_y * scale
        stage = f'<g transform="translate({540.0 - cx * scale + shake_x:.2f} {ty + shake_y:.2f}) scale({scale:.4f})">{body}</g>'
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920"><rect width="1080" height="1920" fill="#000000"/>{SVG_DEFS}{stage}<rect width="1080" height="1920" fill="url(#vignette)"/>{svg_caption_scrim(1080, 1920, 1300)}{place_bubbles(scale, 540.0 - cx * scale + shake_x, ty + shake_y, 1080, 1920)}</svg>'

    if focus_x is None:
        framing = {
            "BEDROOM_WIDE": 1.12, "HALLWAY_3_DOORS": 1.10, "HALLWAY_2_DOORS": 1.12,
            "DUAL_COMPARISON": 1.05, "DUAL_MOM_COMPARISON": 1.05, "FLASHBACK_TABLE": 1.25,
            "SPLIT_WALL_TWO_BEDS": 1.10, "BEDROOM_EMPTY_NIGHTSTAND": 1.20,
        }.get(stype, 1.0)
        if params.get("show_bookshelf"):
            framing = 1.02
        cam_zoom = framing * (1.0 + (push - 1.0) * (0.5 if closeup else 1.0))
        tx = (W / 2.0) * (1.0 - cam_zoom)
        # Anchor on the floor line so characters grow upwards and captions stay clear
        ty = (FLOOR_Y if framing > 1.0 else H / 2.0) * (1.0 - cam_zoom)
    else:
        cam_zoom = zoom * push
        tx = W / 2.0 - focus_x * cam_zoom
        ty = 500.0 - focus_y * cam_zoom
    camera_wrapped = f'<g transform="translate({tx + shake_x:.2f} {ty + shake_y:.2f}) scale({cam_zoom:.4f})">{body}</g>'

    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="#000000"/>{SVG_DEFS}{camera_wrapped}<rect width="{W}" height="{H}" fill="url(#vignette)"/>{svg_caption_scrim(W, H, 900)}{place_bubbles(cam_zoom, tx + shake_x, ty + shake_y, W, H)}</svg>'


def add_hud_and_captions(
    img: Image.Image,
    hud_state: str,
    caption_line: str,
    global_t: float,
) -> Image.Image:
    draw = ImageDraw.Draw(img)
    if img.height > img.width:  # 9:16 Short: big wrapped captions inside the safe area
        f_cap = get_font(62)
        draw.text((60, 150), f"{HUD_PREFIX}   |   {hud_state}", fill=(205, 205, 215), font=get_font(28, mono=True))
        for i, line in enumerate(textwrap.wrap(caption_line.upper(), width=24)):
            draw.text((img.width // 2, 1450 + i * 82), line, fill=(255, 255, 255), font=f_cap,
                      anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0))
        return img
    f_hud = get_font(26, mono=True)
    f_cap = get_font(42, mono=False)

    draw.text((62, 42), f"{HUD_PREFIX}   |   {hud_state}", fill=(205, 205, 215), font=f_hud)

    mm = int(global_t // 60)
    ss = int(global_t % 60)
    ff = int((global_t - int(global_t)) * FPS)
    tc = f"00:{mm:02d}:{ss:02d}:{ff:02d}"
    if int(global_t * 2) % 2 == 0:
        draw.ellipse([1605, 48, 1623, 66], fill=(235, 30, 30))
    draw.text((1638, 42), tc, fill=(205, 205, 215), font=f_hud)

    if caption_line:
        up = caption_line.upper()
        bbox = draw.textbbox((0, 0), up, font=f_cap)
        tw = bbox[2] - bbox[0]
        tx = (W - tw) // 2
        ty = 972
        for ox, oy in [(-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, 2), (-2, 2), (2, -2), (0, 6)]:
            draw.text((tx + ox, ty + oy), up, fill=(0, 0, 0), font=f_cap)
        draw.text((tx, ty), up, fill=(255, 255, 255), font=f_cap)

    return img


def render_svg_to_pil(svg_str: str, size: Tuple[int, int] = (W, H)) -> Image.Image:
    """Rasterize vector scenes above delivery resolution, then downsample cleanly.

    This improves thin SVG outlines, curves and small facial details without
    changing the authored 2D art style or the final video dimensions. Set
    SVG_SUPERSAMPLE=1 to disable the extra render cost on constrained runners.
    """
    if HAS_CAIRO:
        try:
            supersample = float(os.getenv("SVG_SUPERSAMPLE", "1.5"))
        except (TypeError, ValueError):
            supersample = 1.5
        supersample = clamp(supersample, 1.0, 2.0)
        render_size = (
            max(size[0], int(round(size[0] * supersample))),
            max(size[1], int(round(size[1] * supersample))),
        )
        png_bytes = cairosvg.svg2png(
            bytestring=svg_str.encode("utf-8"),
            output_width=render_size[0],
            output_height=render_size[1],
        )
        img = Image.open(BytesIO(png_bytes)).convert("RGB")
        if render_size != size:
            img = img.resize(size, Image.Resampling.LANCZOS)
        return add_glow(img)
    return Image.new("RGB", size, (0, 0, 0))


def add_glow(img: Image.Image) -> Image.Image:
    """Soft bloom around bright shapes (blurred at quarter size to stay fast)."""
    small = img.resize((img.width // 4, img.height // 4))
    halo = small.filter(ImageFilter.GaussianBlur(4)).resize(img.size)
    return ImageChops.screen(img, halo.point(lambda v: int(v * 0.2)))


def add_glitch(img: Image.Image, seed: int) -> Image.Image:
    """VHS-style RGB split and sliced horizontal tearing."""
    rng = random.Random(seed)
    r, g, b = img.split()
    shift = rng.randint(9, 26)
    out = Image.merge("RGB", (ImageChops.offset(r, shift, 0), g, ImageChops.offset(b, -shift, 0)))
    for _ in range(9):
        y = rng.randint(0, img.height - 50)
        band = out.crop((0, y, img.width, y + rng.randint(6, 36)))
        out.paste(ImageChops.offset(band, rng.randint(-90, 90), 0), (0, y))
    return out


# ==============================================================================
# 3. STUDIO VOICE ENGINE (KOKORO -> EDGE-TTS FALLBACK)
# ==============================================================================
# Kokoro runs locally (free, no API key, no quota). The workflow downloads the two model files.
KOKORO_DIR = Path(os.environ.get("KOKORO_DIR", "models/kokoro"))
KOKORO_VOICE = os.environ.get("KOKORO_VOICE") or "am_michael"
_kokoro_engine = None


def tts_kokoro(text: str, out_mp3: Path) -> bool:
    global _kokoro_engine
    try:
        if _kokoro_engine is None:
            from kokoro_onnx import Kokoro
            _kokoro_engine = Kokoro(str(KOKORO_DIR / "kokoro-v1.0.onnx"), str(KOKORO_DIR / "voices-v1.0.bin"))
        samples, rate = _kokoro_engine.create(text, voice=KOKORO_VOICE, speed=0.9, lang="en-us")
        raw_wav = out_mp3.with_suffix(".kokoro.wav")
        with wave.open(str(raw_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(int(rate))
            wf.writeframes((np.clip(samples, -1.0, 1.0) * 32767).astype(np.int16).tobytes())
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(raw_wav), "-ar", "44100", "-ac", "2", str(out_mp3)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
        )
        raw_wav.unlink(missing_ok=True)
        return out_mp3.exists() and out_mp3.stat().st_size > 1000
    except Exception as e:
        print(f"[VOICE] Kokoro warning: {type(e).__name__}: {str(e)[:200]}")
        return False


async def _edge_tts_fallback(text: str, out_mp3: Path):
    comm = edge_tts.Communicate(text, "en-US-AndrewNeural", rate="-10%", pitch="-8Hz")
    await comm.save(str(out_mp3))


def master_voice_audio(in_mp3: Path, out_wav: Path) -> float:
    raw_tmp = out_wav.with_suffix(".pre.wav")
    af_chain = (
        "highpass=f=65,"
        "equalizer=f=135:width_type=o:width=1.2:g=3.8,"
        "equalizer=f=3800:width_type=o:width=1.5:g=2.2,"
        "acompressor=threshold=-18dB:ratio=3:attack=15:release=180:makeup=2.5dB,"
        "alimiter=limit=0.95"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(in_mp3),
            "-af", af_chain,
            "-ar", "44100", "-ac", "2", str(raw_tmp)
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(raw_tmp),
            "-af", "apad=pad_dur=0.30",
            "-ar", "44100", "-ac", "2", str(out_wav)
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )
    raw_tmp.unlink(missing_ok=True)
    with wave.open(str(out_wav), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def synthesize_all_scenes_voice(scenes: List[Dict[str, Any]]) -> List[Tuple[Path, float, str]]:
    print(f"[VOICE] Engine: Kokoro ({KOKORO_VOICE}), edge-tts if it fails")

    # One engine per video: if it fails on any scene, redo the whole video with the next one.
    for engine in ["kokoro", "edge"]:
        results: List[Tuple[Path, float, str]] = []
        for idx, sc in enumerate(scenes):
            text = sc.get("narration", "").strip()
            mp3_path = AUDIO_DIR / f"vo_{idx:03d}.mp3"
            wav_path = AUDIO_DIR / f"vo_{idx:03d}.wav"

            if engine == "kokoro":
                ok = tts_kokoro(text, mp3_path)
                name = f"Kokoro ({KOKORO_VOICE})"
            else:
                asyncio.run(_edge_tts_fallback(text, mp3_path))
                ok, name = True, "edge-tts"
            if not ok:
                print(f"[VOICE] {engine} failed at scene {idx+1:02d}; redoing all scenes with the next engine")
                break

            dur = master_voice_audio(mp3_path, wav_path)
            results.append((wav_path, max(dur, float(sc.get("dur", 6.5))), name))
            print(f"  -> Scene {idx+1:02d}/{len(scenes):02d} voice ready ({dur:.2f}s, {engine}) [{sc.get('type')}]")
        else:
            return results
    raise RuntimeError("No voice engine could synthesize the narration")


# ==============================================================================
# 4. ZERO-WHISTLE DARK FOLEY & SUB-BASS SFX ENGINE
# ==============================================================================
def lowpass_smooth(signal: np.ndarray, window: int = 45) -> np.ndarray:
    """Removes any harsh high-frequency hiss or whistle above ~350 Hz."""
    kernel = np.ones(window, dtype=np.float64) / float(window)
    return np.convolve(signal, kernel, mode="same")


def build_scene_sfx(sfx_name: str, duration: float, out_wav: Path):
    """
    Pure low-frequency physical foley & phase-integrated sub-bass.
    ZERO high-frequency sine waves -> 100% eliminates any whistle or chirp sound.
    """
    sr = 44100
    n = int(sr * duration)
    t = np.linspace(0, duration, n, endpoint=False)
    rng = np.random.default_rng(42)

    # Warm sub-bass room drone (50 Hz & 75 Hz — deep and subtle)
    audio = 0.018 * np.sin(2 * np.pi * 50.0 * t) + 0.010 * np.sin(2 * np.pi * 75.0 * t)

    if sfx_name == "knock":
        for kt in [0.45, 1.05, 1.2]:
            if kt + 0.16 < duration:
                s = int(kt * sr)
                l = int(0.14 * sr)
                lt = np.linspace(0, 0.14, l)
                env = np.exp(-np.linspace(0, 28, l))
                # Deep wooden door knock (92 Hz body + low-passed wood transient)
                wood_body = 0.48 * np.sin(2 * np.pi * 92.0 * lt) * env
                wood_tap = lowpass_smooth(rng.normal(0, 0.25, l), window=35) * np.exp(-np.linspace(0, 55, l))
                audio[s:s+l] += wood_body + wood_tap

    elif sfx_name == "footsteps":
        for ft in np.arange(0.4, duration - 0.3, 0.75):
            s = int(ft * sr)
            l = int(0.12 * sr)
            if s + l < n:
                lt = np.linspace(0, 0.12, l)
                env = np.exp(-np.linspace(0, 26, l))
                step = 0.28 * np.sin(2 * np.pi * 68.0 * lt) * env
                audio[s:s+l] += step

    elif sfx_name == "heartbeat":
        for ht in np.arange(0.3, duration - 0.4, 0.92):
            for off, amp in [(0.0, 0.34), (0.20, 0.22)]:
                s = int((ht + off) * sr)
                l = int(0.13 * sr)
                if s + l < n:
                    lt = np.linspace(0, 0.13, l)
                    env = np.exp(-np.linspace(0, 22, l))
                    audio[s:s+l] += amp * np.sin(2 * np.pi * 46.0 * lt) * env

    elif sfx_name == "lock_click":
        # Heavy mechanical deadbolt thud (NO 1150Hz sine wave!)
        ct = min(1.1, duration * 0.42)
        s = int(ct * sr)
        l = int(0.09 * sr)
        if s + l < n:
            lt = np.linspace(0, 0.09, l)
            env = np.exp(-np.linspace(0, 38, l))
            latch_thud = 0.38 * np.sin(2 * np.pi * 110.0 * lt) * env
            latch_snap = lowpass_smooth(rng.normal(0, 0.35, l), window=18) * np.exp(-np.linspace(0, 65, l))
            audio[s:s+l] += latch_thud + latch_snap

    elif sfx_name == "phone_buzz":
        for bt in [0.45, 1.25]:
            if bt + 0.32 < duration:
                s = int(bt * sr)
                l = int(0.28 * sr)
                lt = np.linspace(0, 0.28, l)
                env = np.sin(np.pi * np.linspace(0, 1, l))
                audio[s:s+l] += 0.16 * np.sin(2 * np.pi * 95.0 * lt) * env

    elif sfx_name == "riser":
        # Phase-integrated low-frequency tension swell (55 Hz -> 115 Hz, NEVER whistles!)
        freqs = np.linspace(55.0, 115.0, n)
        phase = np.cumsum(2.0 * np.pi * freqs / sr)
        swell_env = np.linspace(0.05, 0.85, n) * np.exp(-np.linspace(0, 1.2, n)[::-1])
        rumble = lowpass_smooth(rng.normal(0, 0.12, n), window=65) * swell_env
        audio += 0.07 * np.sin(phase) * swell_env + rumble

    elif sfx_name == "sub_drop":
        # Phase-integrated cinema bass drop (90 Hz -> 30 Hz)
        l = min(n, int(1.8 * sr))
        freqs = np.linspace(90.0, 30.0, l)
        phase = np.cumsum(2.0 * np.pi * freqs / sr)
        env = np.exp(-np.linspace(0, 4.2, l))
        audio[:l] += 0.38 * np.sin(phase) * env

    audio = np.clip(audio, -0.90, 0.90)
    pcm = (audio * 32767).astype(np.int16)
    stereo = np.column_stack([pcm, pcm]).ravel()
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(stereo.tobytes())


# ==============================================================================
# 5. THUMBNAIL GENERATOR (MATCHES SPLIT-DOOR STYLE FOR EACH NEW STORY)
# ==============================================================================
def svg_thumb_victim(px: float, py: float, s: float, look: int = 1) -> str:
    """Huge terrified child, head and shoulders, hands gripping a blanket."""
    blanket = f'<path d="{path_at(px, py, s, "M -120,74 Q -40,48 0,62 Q 60,80 130,66 L 150,200 L -140,200 Z")}" fill="#8B8E9E" stroke="#FFFFFF" stroke-width="{2.6*s:.1f}"/>'
    return svg_head_in_bed(px, py, s, True, look, 0.35) + blanket + svg_gripping_hands(px, py + 63 * s, s * 1.15, 0.35)


def svg_thumb_entity_head(px: float, py: float, s: float, tilt: float) -> str:
    r = 46 * s
    back, front = svg_hair(px, py, s, CAST["adult_hair"], 46, "#101015", outline="#9A9CAA")
    return (f'<g transform="rotate({tilt} {px} {py})">{back}'
            f'<circle cx="{px}" cy="{py}" r="{r:.1f}" fill="url(#deadSkin)" stroke="#FFFFFF" stroke-width="{2.2*s:.1f}" filter="url(#softGlow)"/>'
            f'{front}{svg_creepy_face(px, py, r / 40.0, CAST.get("face", CAST["creepy"][0]), 0.4)}</g>')


def thumbnail_concepts(message: str) -> Dict[str, str]:
    """Four compositions with a full-body monster; each one has a single dominant idea."""
    monster = lambda x, scale, mode="creepy_smile", **kw: svg_parent_or_entity(x, 1020, scale, mode=mode, t_sec=0.4, **kw)
    door = ('<rect x="1180" y="330" width="560" height="690" fill="#3A2708" stroke="#FFFFFF" stroke-width="12"/>'
            '<polygon points="1180,1000 1740,1000 1900,1060 940,1060" fill="url(#doorSpill)"/>'
            + monster(1400, 2.0, head_tilt_deg=-13)
            + '<polygon points="1610,330 1810,290 1810,1060 1610,1020" fill="#14151D" stroke="#FFFFFF" stroke-width="10"/>'
            + '<circle cx="1650" cy="740" r="20" fill="#FFFFFF"/>')
    loom = monster(1400, 2.35, pointing=True, head_tilt_deg=-18)
    face = monster(1390, 2.4, head_tilt_deg=-10)
    wm = textwrap.wrap(message, 15)[:4]
    msg = "".join(f'<text x="960" y="{560 + i*66}" fill="#FFFFFF" font-family="DejaVu Sans, sans-serif" font-size="38" font-weight="bold" text-anchor="middle">{xml_escape(line)}</text>'
                  for i, line in enumerate(wm))
    phone = (f'<rect x="730" y="350" width="460" height="670" rx="56" fill="#12141C" stroke="#FFFFFF" stroke-width="12"/>'
             f'<rect x="760" y="480" width="400" height="{110 + 66*len(wm)}" rx="30" fill="#D61F1F"/>{msg}')
    return {
        "door": door + svg_thumb_victim(500, 720, 3.7, 1),
        "loom": loom + svg_thumb_victim(500, 750, 3.8, 1),
        "face": face + svg_thumb_victim(440, 760, 3.8, 1),
        "phone": phone + svg_thumb_victim(350, 760, 3.2, 1) + monster(1640, 2.1, head_tilt_deg=14),
    }


THUMB_KEYWORDS = {
    "door": r"door|knock|hall|lock|stairs",
    "loom": r"bed|sleep|blanket|pillow|night",
    "face": r"face|voice|mirror|smile|eyes|name",
    "phone": r"phone|text|message|call|screen",
}


def draw_thumb_title(img: Image.Image, white: str, red: str):
    """One big line (white then red) when it stays large enough, otherwise two lines."""
    draw = ImageDraw.Draw(img)
    white, red = white.strip().upper(), red.strip().upper()
    joined = f"{white} {red}".strip()
    size = 250
    while size > 170 and draw.textlength(joined, font=get_font(size, display=True)) > W - 110:
        size -= 5
    if draw.textlength(joined, font=get_font(size, display=True)) <= W - 110:
        font = get_font(size, display=True)
        x = (W - draw.textlength(joined, font=font)) / 2
        for text, color in ((white + " " if white else "", (255, 255, 255)), (red, (255, 32, 32))):
            draw.text((x, 45), text, font=font, fill=color, anchor="la", stroke_width=size // 16, stroke_fill=(0, 0, 0))
            x += draw.textlength(text, font=font)
        return
    y = 20
    for text, color in ((white, (255, 255, 255)), (red, (255, 32, 32))):
        if not text:
            continue
        size = 215
        while size > 70 and draw.textlength(text, font=get_font(size, display=True)) > W - 120:
            size -= 5
        draw.text((W // 2, y), text, font=get_font(size, display=True), fill=color, anchor="ma",
                  stroke_width=max(6, size // 18), stroke_fill=(0, 0, 0))
        y += int(size * 1.05)


def generate_custom_thumbnail(story: Dict[str, Any], out_jpg: Path):
    """Builds four concepts, saves them all and uses the one that best matches the script."""
    title = str(story.get("title", "Do Not Answer"))
    tail = re.split(r"\.\.\.|…|:", title)[-1].replace("#shorts", "").strip().split()
    white = str(story.get("thumb_top_white") or " ".join(tail[:-1][-3:]) or "DON'T")
    red = str(story.get("thumb_top_red") or (tail[-1] if tail else "ANSWER"))
    message = str(story.get("thumb_bubble_1") or "I can see you.")
    text = (title + " " + " ".join(str(sc.get("narration", "")) for sc in story.get("scenes", []))).lower()
    scores = {name: len(re.findall(pattern, text)) + 3 * len(re.findall(pattern, title.lower()))
              + random.random() for name, pattern in THUMB_KEYWORDS.items()}
    best = max(scores, key=scores.get)

    for name, body in thumbnail_concepts(message).items():
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
               f'<rect width="{W}" height="{H}" fill="#000000"/>{SVG_DEFS}'
               f'<g transform="translate(70 175) scale(0.9)">{body}</g><rect width="{W}" height="{H}" fill="url(#vignette)"/></svg>')
        img = render_svg_to_pil(svg)
        draw_thumb_title(img, white, red)
        img.save(str(out_jpg.with_name(f"thumbnail_option_{name}.jpg")), quality=93)
        if name == best:
            img.save(str(out_jpg), quality=95)
    print(f"[THUMBNAIL] Saved 4 options; selected '{best}' -> {out_jpg}")


# ==============================================================================
# 6. VIDEO RENDERER & CONTACT SHEET VERIFIER
# ==============================================================================
def split_caption_chunks(narration: str) -> List[str]:
    words = narration.strip().split()
    if not words:
        return [""]
    chunks = []
    cur = []
    for w in words:
        cur.append(w)
        if len(" ".join(cur)) >= 26 or len(cur) >= 5 or w.endswith((".", "?", "!")):
            chunks.append(" ".join(cur))
            cur = []
    if cur:
        chunks.append(" ".join(cur))
    return chunks


def caption_at(chunks: List[str], t_sec: float, speech_len: float) -> str:
    """Caption on screen at t_sec; each line gets time in proportion to its length."""
    total = sum(len(c) + 4 for c in chunks)
    passed = 0.0
    for chunk in chunks:
        passed += (len(chunk) + 4) / total * speech_len
        if t_sec < passed:
            return chunk
    return chunks[-1] if t_sec < speech_len + 0.6 else ""


COMMAND_WORDS = r"^(don't|do not|never|stay|keep|lock|count|listen|check|look|trust|run|get|tell|say|answer|whisper|hide|follow|open|close|turn|leave|wait|breathe|pretend|act|ignore|stop|just|go|sit|stand|cover|reply|speak|move|call|take|let|remember|think|smile|nod|lie|blink|pull|hold|walk|sleep|stare)\b"


def statement_card(chunks: List[str], caption: str) -> str:
    """Returns the full sentence to show as a big centre card, or "" when this line stays an ordinary caption."""
    if not caption or caption not in chunks:
        return ""
    i = chunks.index(caption)
    j = i
    while j > 0 and not chunks[j - 1].endswith((".", "?", "!")):
        j -= 1
    k = i
    while k < len(chunks) - 1 and not chunks[k].endswith((".", "?", "!")):
        k += 1
    sentence = " ".join(chunks[j:k + 1]).strip()
    # a command can follow a lead-in ("Saturday, stay in bed.") so test the last clause too
    clause = re.split(r"[,;:] ", sentence)[-1].strip()
    if len(clause.split()) > 7 or not sentence.endswith((".", "!")):
        return ""
    if len(sentence.split()) <= 3 or re.match(COMMAND_WORDS, clause.lower()):
        return clause if len(clause.split()) >= 2 else sentence
    return ""


def punch_card(size: Tuple[int, int], sentence: str, local_t: float) -> Image.Image:
    """Big centred statement; the last word is red. The small caption is drawn under it afterwards."""
    img = Image.new("RGB", size, (4, 4, 6))
    draw = ImageDraw.Draw(img)
    words = sentence.upper().split()
    portrait = size[1] > size[0]
    limit = size[0] - 140 if portrait else int(size[0] * 0.62)
    lines = [" ".join(words)]
    if portrait or draw.textlength(lines[0], font=get_font(60)) > limit:
        half = max(1, len(words) // 2)
        lines = [" ".join(words[:half]), " ".join(words[half:])] if len(words) > 1 else lines
    font_size = 120 if portrait else 96
    while font_size > 40 and max(draw.textlength(t, font=get_font(font_size)) for t in lines) > limit:
        font_size -= 4
    pop = 1.0 + 0.10 * (1.0 - smoothstep(0.0, 0.18, local_t))
    font = get_font(int(font_size * pop))
    y = size[1] / 2 - (len(lines) - 1) * font_size * 0.6
    for n, line in enumerate(lines):
        x = (size[0] - draw.textlength(line, font=font)) / 2
        if n == len(lines) - 1:
            head, _, last = line.rpartition(" ")
            if head:
                draw.text((x, y), head + " ", font=font, fill=(247, 247, 250), anchor="lm")
                x += draw.textlength(head + " ", font=font)
            draw.text((x, y), last, font=font, fill=(235, 34, 34), anchor="lm")
        else:
            draw.text((x, y), line, font=font, fill=(247, 247, 250), anchor="lm")
        y += font_size * 1.25
    return add_glow(img)


def draw_float_text(img: Image.Image, words: List[str], local_t: float, dur: float) -> None:
    """One-word feelings next to the character, serif, switching through the list."""
    if not words:
        return
    word = words[min(len(words) - 1, int(local_t / max(0.5, dur / len(words))))]
    portrait = img.height > img.width
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 78 if portrait else 40) \
        if os.path.exists("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf") else get_font(40)
    pos = (img.width // 2 + (0 if portrait else 120), int(img.height * (0.30 if portrait else 0.36)))
    ImageDraw.Draw(img).text(pos, word.upper(), font=font, fill=(247, 247, 250), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))


def render_frame(job: Tuple) -> None:
    """Draws one frame (runs in a worker process)."""
    sc, step, dur, speech_len, chunks, start_t, idx, portrait, cast, out_path = job
    local_t = step / float(ANIM_FPS)
    use_cast(cast)
    size = (1080, 1920) if portrait else (W, H)
    caption = caption_at(chunks, local_t, speech_len)
    card = statement_card(chunks, caption)
    if card and sc.get("type") != "RULE_CARD" and not (sc.get("params", {}).get("rule_intro") and local_t < 1.2):
        img = add_hud_and_captions(punch_card(size, card, local_t), sc.get("hud", "NORMAL"), caption, start_t + local_t)
    else:
        img = render_svg_to_pil(build_scene_svg(sc, local_t, dur=dur, portrait=portrait), size)
        draw_float_text(img, list(sc.get("params", {}).get("float_text") or []), local_t, dur)
        img = add_hud_and_captions(img, sc.get("hud", "NORMAL"), caption, start_t + local_t)
    # Glitch on the opening frames and whenever a new rule hits
    new_rule = sc.get("type") == "RULE_CARD" or bool(sc.get("params", {}).get("rule_intro"))
    if (idx == 0 or new_rule) and local_t < 0.35:
        img = add_glitch(img, idx * 1000 + step)
    # Eased fade-up gives each scene change a softer visual landing.
    if idx and local_t < 0.28:
        fade = smoothstep(0.0, 0.28, local_t)
        img = Image.blend(Image.new("RGB", img.size, (0, 0, 0)), img, fade)
    img.save(out_path, quality=91)


def inspect_video_output(path: Path, expected_width: int, expected_height: int) -> Dict[str, Any]:
    """Fail closed when a generated video is incomplete or misses delivery specs."""
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    )
    metadata = json.loads(probe.stdout or "{}")
    streams = metadata.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    duration = float((metadata.get("format") or {}).get("duration") or 0.0)
    problems = []
    if not path.exists() or path.stat().st_size <= 0:
        problems.append("output file is missing or empty")
    if video is None:
        problems.append("video stream is missing")
    elif (int(video.get("width", 0)), int(video.get("height", 0))) != (expected_width, expected_height):
        problems.append(f"unexpected video dimensions: {video.get('width')}x{video.get('height')}")
    if audio is None:
        problems.append("audio stream is missing")
    if not math.isfinite(duration) or duration <= 0.5:
        problems.append("video duration is missing or too short")
    report = {"path": str(path), "width": int(video.get("width", 0)) if video else 0,
              "height": int(video.get("height", 0)) if video else 0, "duration_seconds": round(duration, 3),
              "video_codec": video.get("codec_name") if video else None,
              "audio_codec": audio.get("codec_name") if audio else None,
              "has_audio": audio is not None, "valid": not problems, "problems": problems}
    if problems:
        raise RuntimeError("Video quality gate failed: " + "; ".join(problems))
    print(f"[QUALITY GATE] PASS {path}: {expected_width}x{expected_height}, {duration:.1f}s, audio present")
    return report

def render_video(scenes: List[Dict[str, Any]], out_mp4: Path, tag: str, portrait: bool, cast: Dict[str, Any]) -> Tuple[float, str, Dict[str, Any]]:
    """Voices, animates and joins one set of scenes into a 16:9 or 9:16 video."""
    voice_data = synthesize_all_scenes_voice(scenes)
    clip_paths: List[Path] = []
    global_t = 0.0
    used_voice_engine = voice_data[0][2] if voice_data else "Mastered Studio"

    with ProcessPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
        for idx, sc in enumerate(scenes):
            vo_wav, dur, _ = voice_data[idx]
            sfx_wav = AUDIO_DIR / f"{tag}_sfx_{idx:03d}.wav"
            mix_wav = AUDIO_DIR / f"{tag}_mix_{idx:03d}.wav"
            build_scene_sfx(sc.get("sfx", "ambience"), dur, sfx_wav)

            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-i", str(vo_wav),
                    "-i", str(sfx_wav),
                    "-filter_complex", "[0:a]volume=1.0[vo];[1:a]volume=0.32[sfx];[vo][sfx]amix=inputs=2:duration=first:dropout_transition=1[a]",
                    "-map", "[a]", "-ar", "44100", "-ac", "2", str(mix_wav)
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
            )

            # Render at ANIM_FPS (10 FPS) for smooth character & prop movement
            n_steps = max(1, int(math.ceil(dur * ANIM_FPS)))
            chunks = split_caption_chunks(sc.get("narration", ""))
            scene_frame_dir = WORK_DIR / f"{tag}_sc_{idx:03d}"
            scene_frame_dir.mkdir(parents=True, exist_ok=True)

            with wave.open(str(vo_wav), "rb") as wf:
                speech_len = max(0.5, wf.getnframes() / float(wf.getframerate()) - 0.3)
            face = cast["creepy"][1 if idx >= len(scenes) * 0.66 else 0]
            jobs = [
                (sc, step, dur, speech_len, chunks, global_t, idx, portrait, {**cast, "face": face},
                 str(scene_frame_dir / f"f_{step:04d}.jpg"))
                for step in range(n_steps)
            ]
            list(pool.map(render_frame, jobs, chunksize=4))

            clip_mp4 = WORK_DIR / f"{tag}_clip_{idx:03d}.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-framerate", str(ANIM_FPS),
                    "-i", str(scene_frame_dir / "f_%04d.jpg"),
                    "-i", str(mix_wav),
                    "-vf", f"fps={FPS},format=yuv420p",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "18",
                    "-c:a", "aac", "-b:a", "192k",
                    "-t", f"{dur:.3f}",
                    "-shortest",
                    str(clip_mp4)
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
            )
            clip_paths.append(clip_mp4)
            global_t += dur
            shutil.rmtree(scene_frame_dir, ignore_errors=True)

    concat_txt = WORK_DIR / f"{tag}_concat.txt"
    concat_txt.write_text("\n".join(f"file '{c.resolve()}'" for c in clip_paths), encoding="utf-8")

    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", str(concat_txt),
            "-c", "copy", str(out_mp4)
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )
    expected_size = (1080, 1920) if portrait else (W, H)
    quality_report = inspect_video_output(out_mp4, expected_size[0], expected_size[1])
    return global_t, used_voice_engine, quality_report


def render_full_video():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)
    if AUDIO_DIR.exists():
        shutil.rmtree(AUDIO_DIR)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    story = generate_original_story()
    scenes = story["scenes"]

    long_cast = make_cast(story)
    print(f"[CAST] Long video: {long_cast}")
    long_mp4 = OUTPUT_DIR / "long_video_16x9.mp4"
    global_t, used_voice_engine, long_quality = render_video(scenes, long_mp4, "long", portrait=False, cast=long_cast)
    print(f"[VIDEO] Saved 16:9 Long Video ({global_t:.1f}s) -> {long_mp4}")

    short_story = generate_short_story(story.get("title", ""))
    short_mp4 = OUTPUT_DIR / "short_video_9x16.mp4"
    short_cast = make_cast(short_story)
    print(f"[CAST] Short: {short_cast}")
    short_t, _, short_quality = render_video(short_story["scenes"], short_mp4, "short", portrait=True, cast=short_cast)
    print(f"[SHORT] Saved 9:16 Short with its own script ({short_t:.1f}s) -> {short_mp4}")
    if short_t > 60:
        print("[SHORT] WARNING: Short is longer than 60 seconds.")

    thumb_jpg = OUTPUT_DIR / "thumbnail_16x9.jpg"
    use_cast({**long_cast, "face": long_cast["creepy"][1]})
    generate_custom_thumbnail(story, thumb_jpg)

    contact_jpg = OUTPUT_DIR / "contact_sheet.jpg"
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(long_mp4),
            "-vf", "fps=1/7,scale=320:180,drawtext=text='%{pts\\:hms}':x=8:y=8:fontsize=16:fontcolor=yellow:box=1:boxcolor=black@0.7,tile=5x8",
            "-frames:v", "1",
            str(contact_jpg)
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )

    pub_txt = OUTPUT_DIR / "publishing_package.txt"
    pub_txt.write_text(
        f"TITLE:\n{story.get('title')}\n\n"
        f"DESCRIPTION:\n{story.get('description')}\n\n"
        f"TAGS:\n{', '.join(story.get('tags', []))}\n\n"
        f"SHORT TITLE:\n{short_story.get('title')}\n\n"
        f"SHORT DESCRIPTION:\n{short_story.get('description', '')}\n",
        encoding="utf-8",
    )

    audit_json = OUTPUT_DIR / "audit_report.json"
    audit_json.write_text(
        json.dumps(
            {
                "status": "SUCCESS",
                "original_story_title": story.get("title"),
                "hud_brand_tag": HUD_PREFIX,
                "renderer": "CairoSVG Continuous 2D Motion Engine",
                "voice_engine": used_voice_engine,
                "scene_count": len(scenes),
                "total_duration_seconds": round(global_t, 2),
                "quality_gate": {"long_video": long_quality, "short_video": short_quality},
                "outputs": {
                    "long_video_16x9": str(long_mp4),
                    "short_video_9x16": str(short_mp4),
                    "short_title": short_story.get("title"),
                    "thumbnail_16x9": str(thumb_jpg),
                    "contact_sheet": str(contact_jpg),
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print("[DONE] All studio outputs generated in output/ directory.")


if __name__ == "__main__":
    render_full_video()
