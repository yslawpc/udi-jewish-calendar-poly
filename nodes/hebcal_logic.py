"""
nodes/hebcal_logic.py
---------------------
Pure-Python (stdlib-only) logic for fetching and interpreting Hebcal API
responses. Reusable by both the PG3 plugin and the standalone script.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

# Numeric codes for the HolidayCode driver. Lets ISY programs branch on
# the active holiday without dealing with strings (ISY drivers are numeric).
HOLIDAY_CODES = {
    "None":                   0,
    "Rosh Hashana":           1,
    "Yom Kippur":             2,
    "Sukkot":                 3,
    "Shmini Atzeret":         4,
    "Simchat Torah":          5,
    "Chanukah":               6,
    "Asara B'Tevet":          7,
    "Tu BiShvat":             8,
    "Purim":                  9,
    "Shushan Purim":         10,
    "Pesach":                11,
    "Yom HaShoah":           12,
    "Yom HaZikaron":         13,
    "Yom HaAtzma'ut":        14,
    "Lag BaOmer":            15,
    "Yom Yerushalayim":      16,
    "Shavuot":               17,
    "Tzom Tammuz":           18,
    "Tish'a B'Av":           19,
    "Tu B'Av":               20,
    "Rosh Hashana LaBehemot": 21,
    "Erev Rosh Hashana":     22,
    "Erev Yom Kippur":       23,
    "Erev Sukkot":           24,
    "Erev Pesach":           25,
    "Erev Shavuot":          26,
    "Tzom Gedaliah":         27,
    "Rosh Chodesh":          28,
}

# Order matters: longer/more-specific titles first.
HOLIDAY_PATTERNS = [
    ("Erev Rosh Hashana",      "Erev Rosh Hashana"),
    ("Erev Yom Kippur",        "Erev Yom Kippur"),
    ("Erev Sukkot",            "Erev Sukkot"),
    ("Erev Pesach",            "Erev Pesach"),
    ("Erev Shavuot",           "Erev Shavuot"),
    ("Rosh Hashana LaBehemot", "Rosh Hashana LaBehemot"),
    ("Rosh Hashana",           "Rosh Hashana"),
    ("Yom Kippur",             "Yom Kippur"),
    ("Shmini Atzeret",         "Shmini Atzeret"),
    ("Simchat Torah",          "Simchat Torah"),
    ("Sukkot",                 "Sukkot"),
    ("Chanukah",               "Chanukah"),
    ("Asara B'Tevet",          "Asara B'Tevet"),
    ("Tu BiShvat",             "Tu BiShvat"),
    ("Shushan Purim",          "Shushan Purim"),
    ("Purim",                  "Purim"),
    ("Pesach",                 "Pesach"),
    ("Yom HaShoah",            "Yom HaShoah"),
    ("Yom HaZikaron",          "Yom HaZikaron"),
    ("Yom HaAtzma",            "Yom HaAtzma'ut"),
    ("Lag BaOmer",             "Lag BaOmer"),
    ("Yom Yerushalayim",       "Yom Yerushalayim"),
    ("Shavuot",                "Shavuot"),
    ("Tzom Tammuz",            "Tzom Tammuz"),
    ("Tish'a B'Av",            "Tish'a B'Av"),
    ("Tu B'Av",                "Tu B'Av"),
    ("Tzom Gedaliah",          "Tzom Gedaliah"),
]

FAST_NAMES = [
    "Yom Kippur",
    "Asara B'Tevet",
    "Ta'anit Esther",
    "Tzom Tammuz",
    "Tish'a B'Av",
    "Tzom Gedaliah",
]

# Hebcal numbers Hebrew months 1=Nisan ... 13=Adar II.
HEBREW_MONTH_NUMS = {
    "Nisan": 1, "Iyyar": 2, "Iyar": 2, "Sivan": 3, "Tamuz": 4, "Tammuz": 4,
    "Av": 5, "Elul": 6, "Tishrei": 7, "Tishri": 7,
    "Cheshvan": 8, "Marcheshvan": 8,
    "Kislev": 9, "Tevet": 10, "Sh'vat": 11, "Shvat": 11, "Shevat": 11,
    "Adar": 12, "Adar I": 12, "Adar II": 13, "Adar 1": 12, "Adar 2": 13,
}


@dataclass
class Status:
    """All the values we'll push to drivers. Order matches DRIVERS list
    in nodes/controller.py."""
    is_shabbos:        int = 0
    is_yomtov:         int = 0
    is_erev_yomtov:    int = 0
    is_cholhamoed:     int = 0
    is_fast:           int = 0
    is_chanukah:       int = 0
    chanukah_candle:   int = 0
    is_rosh_chodesh:   int = 0
    is_assur:          int = 0   # melacha forbidden = shabbos OR yomtov
    mins_to_candle:    int = -1
    mins_to_havdalah:  int = -1
    hdom:              int = 0   # Hebrew day of month
    hmonth:            int = 0   # Hebrew month, 1=Nisan
    holiday_code:      int = 0
    next1_code:        int = 0
    next1_days:        int = 0
    next2_code:        int = 0
    next2_days:        int = 0
    next3_code:        int = 0
    next3_days:        int = 0


def hebcal_url(zip_code: str, israel: bool, candle_min: int,
               havdalah_min: int, start: date, end: date) -> str:
    """Build a Hebcal full-calendar REST URL.

    havdalah_min == 0 means use M=on (tzeit hakochavim, ~50min after sunset).
    Any other value uses fixed m=<minutes>.
    """
    params = {
        "v":     "1",
        "cfg":   "json",
        "maj":   "on",
        "min":   "on",
        "mod":   "on",
        "nx":    "on",
        "ss":    "on",
        "mf":    "on",
        "c":     "on",
        "geo":   "zip",
        "zip":   zip_code,
        "b":     str(candle_min),
        "i":     "on" if israel else "off",
        "start": start.isoformat(),
        "end":   end.isoformat(),
        "lg":    "s",
    }
    if havdalah_min and havdalah_min > 0:
        params["m"] = str(havdalah_min)
    else:
        params["M"] = "on"
    return "https://www.hebcal.com/hebcal?" + urllib.parse.urlencode(params)


def fetch_hebcal(zip_code: str, israel: bool, candle_min: int,
                 havdalah_min: int, start: date, end: date,
                 timeout: int = 30) -> dict[str, Any]:
    url = hebcal_url(zip_code, israel, candle_min, havdalah_min, start, end)
    req = urllib.request.Request(url, headers={"User-Agent": "udi-jewishcal/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8")
    return json.loads(body)


def parse_hdate(hdate: str) -> tuple[int, int]:
    """Parse '15 Nisan 5786' -> (15, 1). Returns (0,0) on failure."""
    if not hdate:
        return (0, 0)
    parts = hdate.strip().split(None, 1)
    if len(parts) < 2:
        return (0, 0)
    try:
        day = int(parts[0])
    except ValueError:
        return (0, 0)
    rest = parts[1].rsplit(" ", 1)[0]  # drop year
    return (day, HEBREW_MONTH_NUMS.get(rest, 0))


def parse_iso(s: str) -> datetime:
    """Parse Hebcal date strings: 'YYYY-MM-DD' (all-day) or full ISO w/ offset."""
    if "T" in s:
        return datetime.fromisoformat(s)
    d = date.fromisoformat(s)
    return datetime(d.year, d.month, d.day)


def detect_holiday_code(title: str) -> int:
    for needle, canonical in HOLIDAY_PATTERNS:
        if needle in title:
            return HOLIDAY_CODES.get(canonical, 0)
    return 0


def is_fast_title(title: str) -> bool:
    return any(name in title for name in FAST_NAMES)


def event_covers(item: dict[str, Any], now_local: datetime) -> bool:
    """Does this all-day Hebcal item describe a state active at now_local?"""
    d = item.get("date", "")
    if "T" in d:
        return False
    return d == now_local.date().isoformat()


def next_holidays(items: list[dict[str, Any]], now_local: datetime,
                  count: int = 3) -> list[tuple[int, int]]:
    """Find the next `count` upcoming holidays.

    Returns a list of (holiday_code, days_away) tuples in chronological order.
    Pads with (0, 0) if fewer than `count` holidays are found in the data.

    Rules:
    - Looks at 'holiday' and 'roshchodesh' items.
    - Erev <X> and Chol HaMoed days are EXCLUDED.
    - Multi-day holidays (Pesach, Sukkos) collapse to their earliest day.
    - Today counts as day 0.
    """
    today = now_local.date()
    seen: dict[int, int] = {}
    for it in items:
        cat = it.get("category", "")
        if cat not in ("holiday", "roshchodesh"):
            continue
        title = it.get("title", "")
        d_raw = it.get("date", "")
        if not d_raw or "T" in d_raw:
            continue
        if title.startswith("Erev "):
            continue
        if ("CH''M" in title or "CH'M" in title or "(CHM)" in title
                or "Chol HaMoed" in title or "Chol ha-Mo'ed" in title
                or "Chol Hamoed" in title or "Chol hamoed" in title):
            continue
        try:
            item_date = date.fromisoformat(d_raw)
        except ValueError:
            continue
        days_away = (item_date - today).days
        if days_away < 0:
            continue
        if cat == "holiday":
            code = detect_holiday_code(title)
        else:
            code = HOLIDAY_CODES["Rosh Chodesh"]
        if not code:
            continue
        if code not in seen or days_away < seen[code]:
            seen[code] = days_away
    ordered = sorted(seen.items(), key=lambda kv: (kv[1], kv[0]))
    result = ordered[:count]
    while len(result) < count:
        result.append((0, 0))
    return result


def compute_status(items: list[dict[str, Any]], now_local: datetime) -> Status:
    """Compute current status from a list of Hebcal items."""
    s = Status()

    # ---- Shabbos / Yom Tov window: find most recent candle-lighting
    # before now and next havdalah after.
    candles_before: datetime | None = None
    candles_title: str = ""
    havdalah_after: datetime | None = None
    next_candle:    datetime | None = None
    next_havdalah:  datetime | None = None

    for it in items:
        cat = it.get("category", "")
        d_raw = it.get("date", "")
        if not d_raw:
            continue
        if cat == "candles":
            try:
                dt = parse_iso(d_raw)
            except ValueError:
                continue
            if dt <= now_local and (candles_before is None or dt > candles_before):
                candles_before = dt
                candles_title = it.get("memo", "") or it.get("title", "")
            if dt > now_local and (next_candle is None or dt < next_candle):
                next_candle = dt
        elif cat == "havdalah":
            try:
                dt = parse_iso(d_raw)
            except ValueError:
                continue
            if dt > now_local and (havdalah_after is None or dt < havdalah_after):
                havdalah_after = dt
            if dt > now_local and (next_havdalah is None or dt < next_havdalah):
                next_havdalah = dt

    in_lit_window = False
    if candles_before is not None and havdalah_after is not None:
        intervening = False
        for it in items:
            if it.get("category") != "havdalah":
                continue
            try:
                dt = parse_iso(it["date"])
            except (KeyError, ValueError):
                continue
            if candles_before < dt <= now_local:
                intervening = True
                break
        in_lit_window = not intervening

    if in_lit_window:
        memo = candles_title or ""
        if memo.startswith("Parashat") or memo.startswith("Parshat"):
            s.is_shabbos = 1
        else:
            s.is_yomtov = 1
            if now_local.weekday() == 5:  # Saturday
                s.is_shabbos = 1

    # ---- All-day items overlapping today (also fills hdate fields)
    yom_tov_today = False
    holiday_code_today = 0
    erev_yomtov_today = False

    for it in items:
        if not event_covers(it, now_local):
            continue
        cat = it.get("category", "")
        subcat = it.get("subcat", "")
        title = it.get("title", "")

        if s.hdom == 0:
            d, m = parse_hdate(it.get("hdate", ""))
            if d:
                s.hdom, s.hmonth = d, m

        if cat == "holiday":
            yomtov_flag = bool(it.get("yomtov", False))

            if subcat == "fast" or is_fast_title(title):
                s.is_fast = 1
            if "Chanukah" in title:
                s.is_chanukah = 1
                if ":" in title:
                    tail = title.split(":", 1)[1].strip()
                    digits = "".join(c for c in tail if c.isdigit())
                    if digits:
                        try:
                            s.chanukah_candle = int(digits)
                        except ValueError:
                            pass

            # Chol Hamoed: Hebcal emits "Pesach III (CH''M)" / "Sukkot III (CH''M)"
            is_chm = ("CH''M" in title or "CH'M" in title or "(CHM)" in title
                      or "Chol HaMoed" in title or "Chol ha-Mo'ed" in title
                      or "Chol Hamoed" in title or "Chol hamoed" in title)
            if is_chm:
                s.is_cholhamoed = 1

            if title.startswith("Erev "):
                erev_yomtov_today = True

            # Hebcal's authoritative yomtov:true flag.
            if yomtov_flag:
                yom_tov_today = True

            code = detect_holiday_code(title)
            if code and not holiday_code_today:
                holiday_code_today = code

        elif cat == "roshchodesh":
            s.is_rosh_chodesh = 1

    if yom_tov_today:
        s.is_yomtov = 1
    if erev_yomtov_today:
        s.is_erev_yomtov = 1
    if holiday_code_today:
        s.holiday_code = holiday_code_today

    s.is_assur = 1 if (s.is_shabbos or s.is_yomtov) else 0

    # ---- Time until next candle / havdalah (clamped to 24h window) ----
    if next_candle is not None:
        delta = next_candle - now_local
        if 0 <= delta.total_seconds() <= 24 * 3600:
            s.mins_to_candle = int(delta.total_seconds() // 60)
    if next_havdalah is not None:
        delta = next_havdalah - now_local
        if 0 <= delta.total_seconds() <= 24 * 3600:
            s.mins_to_havdalah = int(delta.total_seconds() // 60)

    return s
