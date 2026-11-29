"""Everything personal lives here, so the renderer stays generic."""

LOGIN = "shivendirank"
NAME_FIRST = "Shiva"
NAME_LAST = "Kabalee."
PROMPT = "shiva@kabalee:~$ whoami"
ROLE = "Cybersecurity Engineering · University of Kansas"
CERT = "AppSec · Cloud · AI"
MOTTO = ["Hack.", "Build.", "Repeat."]
STATUS = "Open to security internships and hackathon teams"
SITE = "https://shivakabalee.me"

# Brand, matched to shivakabalee.me (app/globals.css)
BG = "#0a0a0a"
SURFACE = "#111111"
ACCENT = "#C8FF00"
TEXT = "#f0f0f0"
MUTED = "#8a8a8a"
DIM = "#555555"
BORDER = "rgba(255,255,255,0.09)"

TILES = [
    {
        "key": "hack",
        "label": "01 / HACK",
        "value": "4",
        "caption": "hackathon builds",
        "sub": "UBC · Blockathon · MBC · Monad",
        "href": "https://github.com/shivendirank?tab=repositories",
    },
    {
        "key": "secure",
        "label": "02 / SECURE",
        "value": "AppSec",
        "caption": "security focus",
        "sub": "network · identity · risk",
        "href": SITE + "/about",
        "inverse": True,
    },
    {
        "key": "ship",
        "label": "03 / SHIP",
        "value": "@public_repos",  # filled from data/profile.json
        "caption": "public repos",
        "sub": "Python · TypeScript · Next.js",
        "href": SITE + "/work",
    },
]

FEATURED = [
    {
        "repo": "UBC-Hackathon-Austin",
        "title": "Thin Ice",
        "event": "UBC 2026 Hackathon",
        "angle": "Flags thin or contradictory prediction markets at executable prices and hashes each risk assessment onto Solana so other programs can pause on bad data.",
        "stack": ["Python", "Solana", "MCP"],
    },
    {
        "repo": "BlockathonKU",
        "title": "Flight Chain",
        "event": "Blockathon KU",
        "angle": "Crash telemetry from an Arduino IMU is anchored to IPFS as tamper-evident evidence, then an XRPL digital-twin NFT and rescue escrow update.",
        "stack": ["Next.js", "XRPL", "IPFS"],
    },
    {
        "repo": "Atlas-Hackathon",
        "title": "Atlas Medical",
        "event": "MBC Hackathon · Base",
        "angle": "Medical records shared only between verified parties, with queue-based verification across providers, patients and supply chains.",
        "stack": ["TypeScript", "Redis", "Base"],
    },
    {
        "repo": "KUBI-Sigma-Males-Project",
        "title": "KUBI Confessions",
        "event": "Monad Blitz Hackathon",
        "angle": "Real-time anonymous posting with one vote per user, threads and a token economy.",
        "stack": ["TypeScript", "Firebase", "Monad"],
    },
]
