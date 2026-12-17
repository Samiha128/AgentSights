"""
Makes human-sounding two-voice test calls with Google's Gemini text-to-speech, from scenarios.json.
Runs on YOUR PC. The API key comes from an env variable or a `.env` file next to this script (never from the code).

  python make_gemini_audio.py --list                 list the scenarios and what each one should show
  python make_gemini_audio.py excellent_agent_resolved rude_agent_angry_customer
  python make_gemini_audio.py --all                  all scenarios (one request each)

Output: out/<scenario>.wav (24 kHz mono). Python 3 only, nothing to pip install.
Add your own call: copy a block in scenarios.json (who = Agent or Customer, plus a one-line `expect`).
"""
import base64, json, os, sys, time, urllib.error, urllib.request, wave

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://generativelanguage.googleapis.com/v1beta"
AGENT_VOICE, CUSTOMER_VOICE = "Kore", "Puck"  # prebuilt voices: a woman and a man (try others: Aoede, Charon, Fenrir, Zephyr)
scenarios = json.load(open(os.path.join(HERE, "scenarios.json"), encoding="utf-8"))
args = sys.argv[1:]

if not args or args == ["--list"]:
    for name, s in scenarios.items():
        print(f"{name:32} {len(s['lines']):2} lines  expect: {s['expect']}")
    sys.exit(0 if args else "\nChoose scenario names, or --all.")
names = list(scenarios) if args == ["--all"] else args
unknown = [n for n in names if n not in scenarios]
if unknown:
    sys.exit(f"Unknown scenario: {', '.join(unknown)} (see --list)")


def _read_dotenv():
    path = os.path.join(HERE, ".env")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8-sig"):
            name, sep, value = line.strip().partition("=")
            if sep and name.strip() == "GEMINI_API_KEY":
                return value.strip().strip("\"'")


KEY = os.environ.get("GEMINI_API_KEY") or _read_dotenv()
if not KEY:
    sys.exit("Set GEMINI_API_KEY first, or put it in a .env file next to this script.")


def call(path, body=None):
    req = urllib.request.Request(f"{BASE}/{path}", data=None if body is None else json.dumps(body).encode(),
                                 headers={"x-goog-api-key": KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {"_error": f"HTTP {e.code}: {e.read().decode()[:500]}", "_code": e.code}


def pick_tts_model():
    if os.environ.get("GEMINI_TTS_MODEL"):
        return os.environ["GEMINI_TTS_MODEL"]
    resp = call("models?pageSize=200")  # model names change: ask the API which TTS models this key can use
    if "_error" in resp:
        sys.exit(resp["_error"])
    tts = [m["name"].split("/")[-1] for m in resp["models"] if "tts" in m["name"] and "generateContent" in m.get("supportedGenerationMethods", [])]
    if not tts:
        sys.exit("No TTS model is available for this key. Set GEMINI_TTS_MODEL yourself.")
    return ([m for m in tts if "flash" in m] or tts)[0]


model = pick_tts_model()
print("Using model:", model)
voice = lambda name: {"prebuiltVoiceConfig": {"voiceName": name}}
os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
for name in names:
    s = scenarios[name]
    text = ("Read this phone call between a call-centre agent and a customer, like a real recording. " + s["style"] + "\n\n"
            + "\n".join(f"{l['who']}: {l['text']}" for l in s["lines"]))
    body = {"contents": [{"parts": [{"text": text}]}], "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {
        "multiSpeakerVoiceConfig": {"speakerVoiceConfigs": [
            {"speaker": "Agent", "voiceConfig": voice(AGENT_VOICE)}, {"speaker": "Customer", "voiceConfig": voice(CUSTOMER_VOICE)}]}}}}
    for attempt in range(3):
        resp = call(f"models/{model}:generateContent", body)
        if resp.get("_code") == 429:  # free-tier rate limit: wait and retry
            print(f"{name}: rate limited, waiting 40 s ..."); time.sleep(40); continue
        break
    if "_error" in resp:
        print(f"{name}: FAILED {resp['_error']}"); continue
    try:
        pcm = base64.b64decode(resp["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])  # raw 16-bit mono PCM, 24 kHz
    except (KeyError, IndexError):
        print(f"{name}: FAILED no audio in the answer: {str(resp)[:300]}"); continue
    out = os.path.join(HERE, "out", f"{name}.wav")
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
    print(f"{name}: saved out/{name}.wav ({len(pcm) / 48000:.0f} s). Expected: {s['expect']}")
