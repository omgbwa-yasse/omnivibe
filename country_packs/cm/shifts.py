"""Country data of module 78 for Cameroon (labour code, law 92/007). VERIFY: values to be confirmed by a lawyer."""

SETTINGS = {
    "work.legal_weekly_hours": "40",   # VERIFY art. 80: 40 h per week (non-agricultural)
    "rest.daily_hours": 11,            # VERIFY: daily rest between two shifts
    "rest.weekly_hours": 24,           # VERIFY art. 88: at least 24 consecutive hours per week
    "max.daily_hours": 10,             # VERIFY: maximal daily duration
    "max.weekly_hours": 48,            # VERIFY: maximal weekly duration, overtime included
    "night.range": "22:00-06:00",      # VERIFY art. 81: night work between 22:00 and 06:00
}

# code, name, start, end, break minutes, colour, kind
SHIFT_TYPES = [
    ("J", "Journée", "08:00", "17:00", 60, "#2563eb", "work"),
    ("M", "Matin", "06:00", "14:00", 30, "#16a34a", "work"),
    ("AM", "Après-midi", "14:00", "22:00", 30, "#d97706", "work"),
    ("N", "Nuit", "22:00", "06:00", 30, "#4f46e5", "work"),
    ("AST", "Astreinte", "18:00", "08:00", 0, "#6b7280", "on_call"),
]

# code, name, days (shift codes, "" = rest)
CYCLES = [
    ("3X8", "3×8 (2 matins, 2 après-midi, 2 nuits, 4 repos)", ["M", "M", "AM", "AM", "N", "N", "", "", "", ""]),
    ("2X12", "2×12 (2 jours, 2 repos)", ["J", "J", "", ""]),
    ("5-2", "5 jours / 2 repos", ["J", "J", "J", "J", "J", "", ""]),
]
