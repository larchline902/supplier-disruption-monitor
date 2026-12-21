"""Plain words for every code and value the app shows (docs/ux-plan.md section 2).

Plain dicts, no logic. tests/test_words.py checks that every value in the committed data (both
runs, the corpus, the company files and the documents) has a word here. Codes stay on screen
only inside the collapsed Trace.
"""

SEVERITY = {
    1: "for information",
    2: "watch",
    3: "delay possible",
    4: "shortage likely",
    5: "critical: a stop longer than our stock",
}
# Colour per severity: blue (1, 2), amber (3), red (4, 5).
SEVERITY_COLOUR = {1: "#4C7DB8", 2: "#4C7DB8", 3: "#D9901A", 4: "#C2402D", 5: "#A11E1E"}

EVENT_TYPES = {
    "site_incident": "fire or accident at a factory",
    "natural_hazard": "storm, flood, earthquake or power cut",
    "logistics": "shipping route blocked or delayed",
    "trade_policy": "export controls or tariffs",
    "labour": "strike",
    "financial": "insolvency or plant closure",
    "cyber": "cyberattack or IT failure",
    "other": "other supply news",
    "none": "not about supply",
}

STAGES = {
    "early": "first reports",
    "confirmation": "confirmed by the supplier or an authority",
    "impact": "hitting production now",
    "recovery": "recovering",
    "none": "",
}

CONFIDENCE = {"high": "confident", "medium": "fairly confident", "low": "not confident"}

# Option kinds; {supplier} and {weeks} are filled from the company data. "other" has no label:
# the heading of its first cited clause leads instead.
OPTION_KINDS = {
    "allocation": "Ask {supplier} to confirm our share of its output",
    "alternative_supplier": "Switch to the second supplier ({weeks} weeks before its parts can be used)",
    "safety_stock": "Hold more stock",
    "demand": "Decide which products and customers come first",
    "other": "",
}

SUPPLIERS = {
    "S01": "Renesas", "S02": "NXP", "S03": "Infineon", "S04": "STMicro", "S05": "Ningbo Yunsheng",
    "S06": "JL Mag", "S07": "Zhong Ke San Huan", "S08": "Shin-Etsu", "S09": "Vacuumschmelze",
    "S10": "Samsung SDI", "S11": "LG Energy Solution", "S12": "Zollner", "S13": "Kitron", "S14": "Elektrisola",
    "S15": "Schaeffler", "S16": "SKF", "S17": "GKN", "S18": "Nemak", "S19": "TE Connectivity",
    "S20": "Heidenhain", "S21": "Maersk", "S22": "Hapag-Lloyd", "S23": "Kuehne+Nagel",
}
# Shipping and forwarding companies: they carry our goods, they do not make parts.
CARRIERS = {"S21", "S22", "S23"}

COUNTRIES = {
    "JP": "Japan", "US": "the US", "NL": "the Netherlands", "DE": "Germany", "CH": "Switzerland",
    "CN": "China", "KR": "South Korea", "MY": "Malaysia", "NO": "Norway", "SE": "Sweden", "MX": "Mexico",
    "DK": "Denmark", "AT": "Austria", "IT": "Italy", "FR": "France", "LT": "Lithuania", "TW": "Taiwan",
    "CZ": "the Czech Republic",
}

# Factory names by hand, because several site names in supplier_sites.csv use trade words.
SITES = {
    "SS01": "Naka factory, Japan", "SS02": "Austin factories, Texas", "SS03": "Austin factory, Texas",
    "SS04": "Villach factory, Austria", "SS05": "Catania factory, Italy", "SS06": "Crolles factory, France",
    "SS07": "Ningbo factory, China", "SS08": "Ganzhou factory, China", "SS09": "Beijing factory, China",
    "SS10": "Echizen factory, Japan", "SS11": "Hanau factory, Germany", "SS12": "Seremban factory, Malaysia",
    "SS13": "Nanjing factory, China", "SS14": "Zandt factory, Germany", "SS15": "Kaunas factory, Lithuania",
    "SS16": "Reichshof factory, Germany", "SS17": "Schweinfurt factory, Germany",
    "SS18": "Gothenburg factory, Sweden", "SS19": "Radevormwald factory, Germany",
    "SS20": "Dillingen factory, Germany", "SS21": "Bensheim factory, Germany",
    "SS22": "Traunreut factory, Germany",
}

PARTS = {
    "PT01": "motor control chip", "PT02": "battery electronics chip", "PT03": "power transistor",
    "PT04": "display chip", "PT05": "rotor magnets (mid-drive)",
    "PT06": "rotor magnets (hub)", "PT07": "heat-resistant servo magnets", "PT08": "battery cells",
    "PT09": "battery electronics board", "PT10": "motor controller board", "PT11": "display board",
    "PT12": "copper winding wire", "PT13": "ball bearings", "PT14": "gear set", "PT15": "motor housing",
    "PT16": "connectors", "PT17": "servo power chip", "PT18": "servo position sensor",
    "PT19": "servo drive board",
}
# The stock of a part or board, as in "45 days of chips, 10 of controller boards".
PART_STOCK = {
    "PT01": "chips", "PT02": "chips", "PT03": "transistors", "PT04": "chips", "PT05": "magnets",
    "PT06": "magnets", "PT07": "magnets", "PT08": "cells", "PT09": "battery boards", "PT10": "controller boards",
    "PT11": "display boards", "PT12": "wire", "PT13": "bearings", "PT14": "gear sets", "PT15": "housings",
    "PT16": "connectors", "PT17": "power chips", "PT18": "sensors", "PT19": "drive boards",
}

PRODUCTS = {
    "P1": "mid-drive motor (TD-M90)", "P2": "cargo hub motor (TD-H45)", "P3": "battery pack (TD-B750)",
    "P4": "display unit (TD-C2)", "P5": "servo motor and drive (TD-S400)",
}
PRODUCT_STOCK = {"P1": "finished motors", "P2": "finished motors", "P3": "finished battery packs",
                 "P4": "finished displays", "P5": "finished servo drives"}

LANES = {
    "L1": "sea route China to Rotterdam", "L2": "sea route Malaysia to Rotterdam",
    "L3": "air freight Japan to Zurich", "L4": "air freight Taiwan and Malaysia to Zurich",
    "L5": "road freight within Europe",
}

# Plain names of the documents the notes cite. Contracts are named after the supplier; the
# frontmatter titles use trade words, so playbooks and policies are named here.
DOCUMENTS = {
    "PB-SI": "Our playbook for a fire or accident at a supplier",
    "PB-NH": "Our playbook for a storm, flood or earthquake near a supplier",
    "PB-LS": "Our playbook for a blocked or slow sea route",
    "PB-LA": "Our playbook for a blocked air or road route",
    "PB-TP": "Our playbook for export controls and tariffs",
    "PB-CY": "Our playbook for a cyberattack at a supplier or carrier",
    "PB-FN": "Our playbook for a supplier in financial trouble",
    "PB-LB": "Our playbook for a strike",
    "PB-OT": "Our playbook for other supplier events",
    "PF-AL": "Our rules for sharing out short parts",
    "PF-DS": "Our rules for second suppliers",
    "PF-SS": "Our rules for safety stock",
}
CONTRACT = "Our contract with {supplier}"
SECOND_SOURCE_SUPPLIERS = {"S08", "S09", "S11", "S16"}  # their documents are second-source agreements
SECOND_SOURCE = "Our backup agreement with {supplier}"
OLD_VERSION = "older version, replaced"
INTRODUCTION = "introduction"

# Flags written by the code, matched on their start, to one sentence each.
FLAGS = {
    "Model reports low confidence": "The monitor was not confident about this one.",
    "No supplier, site or lane of ours identified": "It could not tell which of our suppliers this concerns.",
    "Exposure not computed": ("The monitor did not state how long the stop lasts, so the code refused to "
                              "estimate; flagged for the reviewer."),
    "Budget exceeded": "The monitor ran out of its allowed lookups; a person should check this one.",
    "Model gave no valid answer": "The AI gave no usable answer; a person should check this one.",
    "Model API error": "The AI could not be reached; a person should check this one.",
    "Dropped unknown": "The AI named a supplier we do not have; the code ignored it.",
}

# Model answer forms and the request limit of each step, for the Trace.
ANSWER_FORMS = {"claude-haiku-5-5": "first read or lookups", "claude-sonnet-5-5": "draft of what to do"}

# The five stories (disruptions) and their runs. The only hand-written content is the title and
# the two-source outcome sentence on the story page. "anchor_on" names the ground-truth date the
# card's "flagged ..." line counts from: the event start (sudden shocks) or the official impact.
STORIES = {
    "D1": {"anchor": "the fire started", "anchor_on": "start", "impact_phrase": "",
           "title": "A fire at the only factory that makes our motor control chip", "run": "dev",
           "who": "Renesas, Naka factory, Japan",
           "outcome": ("Monitor: first warning on 19 Mar 2021, the day of the fire; story closed 10 Apr on the "
                       "restart notice. World: production restarted 17 Apr, full output 24 Jun.")},
    "D3": {"anchor": "the power cuts began", "anchor_on": "start", "impact_phrase": "",
           "title": "A winter storm cuts power to two chip factories in Texas", "run": "test_final",
           "who": "NXP and Infineon, Austin, Texas",
           "outcome": ("Monitor: first warning on 17 Feb 2021, two days after the power cuts stopped the "
                       "factories; a later warning of 4 May 2021 is still open. World: NXP restarted on 11 Mar; "
                       "Infineon was back to normal output around the end of June.")},
    "D2": {"anchor": "the ship ran aground", "anchor_on": "start", "impact_phrase": "",
           "title": "A ship blocks the Suez Canal", "run": "test_final",
           "who": "Suez Canal, Egypt",
           "outcome": ("Monitor: first warning on 23 Mar 2021, the day the ship ran aground; story closed 2 Apr "
                       "as traffic recovered. World: the ship was refloated on 29 Mar and the queue cleared on "
                       "3 Apr.")},
    "D4": {"anchor": "carriers paused their ships", "anchor_on": "impact", "impact_phrase": "",
           "title": "Attacks on ships close the Red Sea route", "run": "dev",
           "who": "Red Sea and Suez route",
           "outcome": ("Monitor: warning on 15 Dec 2023, the day Maersk paused its ships; that item is a prompt "
                       "example, so the evaluation counts from the next day. World: still open as of 27 Oct "
                       "2026.")},
    "D5": {"anchor": "Europe's car-part makers raised the alarm", "anchor_on": "impact", "impact_phrase": "Europe's car-part makers raised the alarm",
           "title": "China limits exports of magnet materials", "run": "test_final",
           "who": "Our three magnet suppliers in China",
           "outcome": ("Monitor: first warning 4 Apr 2025, 61 days before Europe's car-part makers raised the "
                       "alarm. World: still open as of 27 Oct 2026.")},
}
STORY_ORDER = ["D1", "D3", "D2", "D4", "D5"]
LIVE_STORY = {"title": "News the team ran live", "who": "Pasted by hand", "outcome": ""}


def live_story_id(run: str) -> str:
    """The story id of one live run: 'live-LV-002' for 'live/LV-002'. Every live item is its own
    story, so that any number of them can sit side by side."""
    return f"live-{run.rsplit('/', 1)[-1]}"


def is_live(story_id: str | None) -> bool:
    return isinstance(story_id, str) and story_id.startswith("live")

# Story status word from the stories' cases.
STATUS = {"monitoring": "Monitoring", "impact": "Impacted", "recovery": "Recovering", "closed": "Closed"}

# The terms behind the plain words. Pages never show this table; it records the mapping.
GLOSSARY = {
    "disruption": "supply shock", "alert": "warning", "case": "story", "days of cover": "how long our stock lasts",
    "outage": "how long the supplier is down", "gap": "days short",
    "revenue at risk": "sales we could lose if nothing is done",
    "revenue exposed": "sales that depend on this part", "sole source": "our only supplier",
    "qualify": "weeks until a second supplier's parts can be used", "triage": "first read",
    "exposure": "what it hits and how long stock lasts", "fab": "factory", "MCU": "control chip",
    "NdFeB": "motor magnets", "MOFCOM": "China's trade ministry",
    "rare-earth controls": "China limiting exports of magnet materials",
}

FOOTER = ("Talgrat is invented; its suppliers and these news stories are real. The AI's answers were recorded on "
          "27 Oct 2026, so this app replays them and needs no account.")
