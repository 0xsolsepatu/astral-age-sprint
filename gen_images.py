#!/usr/bin/env python3
"""Generate the 8 shot images for ASTRAL AGE via Pollinations flux (free, 0 Pollen).
Writes assets/shot-0.png .. shot-7.png (1024x1792), one per story beat.
Character: Lyra, a hooded traveller in a flowing silver-violet cloak, original.
Style: 1980s airbrushed New Age space-fantasy poster art.
"""
import base64
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

BASE = "https://gen.pollinations.ai/v1"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

STYLE = ("1980s airbrushed New Age fantasy poster art, vibrant airbrushed colour, "
         "glowing neon pink and cyan, chrome highlights, soft dreamlike light, "
         "vertical 9:16 composition, no text, no watermark, no logo")

SHOTS = [
    ("shot-0", "A hooded traveller in a flowing silver-violet cloak seen from behind, standing on a chrome sand dune under a huge ringed planet and a swirling magenta nebula sky, stars everywhere, sense of wonder, epic wide shot"),
    ("shot-1", "The same hooded traveller in a silver-violet cloak raising one hand toward the sky, a huge glowing golden sigil circle of runes igniting in the purple nebula sky above her, magical light on her cloak"),
    ("shot-2", "The hooded traveller in a silver-violet cloak walking on a glowing path toward a city of crystal spires and chrome pyramids under a teal and pink nebula sky, tiny figure, vast scale"),
    ("shot-3", "Close-up portrait of the hooded traveller, a young woman with starlight glowing in her eyes, hood framing her face, holding a glowing crystal orb that lights her face in cyan and magenta, 80s airbrush fantasy"),
    ("shot-4", "The hooded traveller in a silver-violet cloak casting a spell, beams of neon light and floating glowing runes swirling around her raised hands, crystal shards floating, deep purple space background"),
    ("shot-5", "A majestic luminous star-whale creature swimming through a colourful nebula above a mirror chrome sea, tiny hooded traveller in silver-violet cloak watching from a chrome rock in the foreground"),
    ("shot-6", "The hooded traveller in a silver-violet cloak standing on a floating chrome platform above the clouds, a glowing circular portal opening before her in dawn colours of orange pink and violet, stars fading"),
    ("shot-7", "The hooded traveller in a silver-violet cloak turning to face the viewer, hood down, smiling warmly, standing under twin moons in a glowing nebula sky, chrome dunes and crystal flowers around her, triumphant finale"),
]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def gen(name, prompt, size="1024x1792", tries=3):
    out_path = os.path.join(OUT, name + ".png")
    if os.path.exists(out_path) and os.path.getsize(out_path) > 50000:
        print(f"SKIP {name} (exists)")
        return out_path
    payload = {"model": "flux", "prompt": prompt + ". " + STYLE, "n": 1, "size": size}
    for attempt in range(1, tries + 1):
        try:
            body = json.dumps(payload).encode()
            req = urllib.request.Request(BASE + "/images/generations", data=body,
                                         headers={"Content-Type": "application/json"})
            add_surrogate_to_request(req, "custom.pollinations", allowed_hosts=["gen.pollinations.ai"])
            with urllib.request.build_opener(NoRedirect()).open(req, timeout=180) as resp:
                data = read_json_response(resp)
            item = data["data"][0]
            if item.get("b64_json"):
                raw = base64.b64decode(item["b64_json"])
            elif item.get("url"):
                with urllib.request.urlopen(item["url"], timeout=180) as r:
                    raw = r.read()
            else:
                raise RuntimeError(f"no image in response: {str(data)[:300]}")
            with open(out_path, "wb") as f:
                f.write(raw)
            print(f"OK {name}: {len(raw)} bytes")
            return out_path
        except Exception as e:
            print(f"TRY {attempt} {name} FAILED: {e}")
            time.sleep(5)
    raise SystemExit(f"FAILED {name} after {tries} tries")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, prompt in SHOTS:
        gen(name, prompt)
    print("ALL DONE")
