KNOWN_OEMS = [
    "Alzmetall", "Arboga", "Axminster", "Baileigh", "Batliboi", "Bernardo",
    "BFW", "Bosch", "Clarke", "Craftsman", "Delta", "Einhell", "Esskay",
    "Flott", "Fobco", "Grizzly", "Haas", "HMT", "Holzmann", "ITCO", "JET",
    "Jyoti CNC", "Knuth", "Macpower", "Makita", "Meddings", "Meyer", "NOVA",
    "Optimum", "Pathak", "Powermatic", "Prakash", "Precision Matthews",
    "Proxxon", "Rajesh", "Rikon", "Rong Fu", "Ryobi", "Scheppach", "Sealey",
    "Sherline", "Shop Fox", "Siddhapura", "SIEG", "Skil", "Strands", "Syil",
    "Teknatool", "Tormach", "Vikram", "Warco", "Weiss", "WEN",
]

KNOWN_OEMS_LOWER = {name.lower(): name for name in KNOWN_OEMS}

MACHINE_TYPES = ["pillar_drill", "mill_drill", "drill_press"]

GENERATION_OPTIONS = {
    "pillar_drill": [
        {"value": "gen1", "label": "Gen 1 — Belt-Drive Manual (pulley hood & toggle switch)"},
        {"value": "gen2", "label": "Gen 2 — Geared Head (speed-shift levers)"},
        {"value": "gen3", "label": "Gen 3 — Digital / Smart Electronic (OLED/LED panel)"},
    ],
    "mill_drill": [
        {"value": "gen1", "label": "Gen 1 — Round-Column Belt-Drive"},
        {"value": "gen2", "label": "Gen 2 — Square-Column / DRO"},
        {"value": "gen3", "label": "Gen 3 — Enclosed Benchtop CNC"},
    ],
    "drill_press": [
        {"value": "gen1", "label": "Gen 1 — Stepped Belt-Pulley Manual"},
        {"value": "gen2", "label": "Gen 2 — Digital Variable Speed"},
        {"value": "gen3", "label": "Gen 3 — Smart Direct-Drive (DVR)"},
    ],
}
