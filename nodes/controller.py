"""
nodes/controller.py
-------------------
The Jewish Calendar controller node. Exposes 14 drivers reflecting current
Jewish-calendar state. shortPoll fetches Hebcal and updates them.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import udi_interface

from . import hebcal_logic

LOGGER = udi_interface.LOGGER
Custom = udi_interface.Custom


class JewishCalendarController(udi_interface.Node):
    """Single controller node holding all calendar status as drivers."""

    id = "jcal_ctrl"

    # Driver list - must match nodedef/editor XML.
    # ST is conventional for node status (1 = node server running).
    # GV0..GV13 hold the calendar status flags.
    #
    # UOM 2  = boolean (0/1)
    # UOM 25 = raw integer
    # UOM 56 = raw value (generic)
    # UOM 45 = minutes
    # UOM 51 = percent (we don't use this here)
    drivers = [
        {"driver": "ST",   "value": 0, "uom": 2},   # node server status
        {"driver": "GV0",  "value": 0, "uom": 2},   # IsShabbos
        {"driver": "GV1",  "value": 0, "uom": 2},   # IsYomTov
        {"driver": "GV2",  "value": 0, "uom": 2},   # IsErevYomTov
        {"driver": "GV3",  "value": 0, "uom": 2},   # IsCholHamoed
        {"driver": "GV4",  "value": 0, "uom": 2},   # IsFastDay
        {"driver": "GV5",  "value": 0, "uom": 2},   # IsChanukah
        {"driver": "GV6",  "value": 0, "uom": 56},  # ChanukahCandle (0-8)
        {"driver": "GV7",  "value": 0, "uom": 2},   # IsRoshChodesh
        {"driver": "GV8",  "value": 0, "uom": 2},   # IsAssur (melacha forbidden)
        {"driver": "GV9",  "value": -1, "uom": 45}, # MinutesToCandleLighting
        {"driver": "GV10", "value": -1, "uom": 45}, # MinutesToHavdalah
        {"driver": "GV11", "value": 0, "uom": 56},  # HebrewDayOfMonth
        {"driver": "GV12", "value": 0, "uom": 56},  # HebrewMonth (1=Nisan..13=AdarII)
        {"driver": "GV13", "value": 0, "uom": 25},  # HolidayCode (see hebcal_logic.HOLIDAY_CODES)
        {"driver": "GV14", "value": 0, "uom": 25},  # NextHolidayCode
        {"driver": "GV15", "value": 0, "uom": 56},  # NextHolidayDays
        {"driver": "GV16", "value": 0, "uom": 25},  # Next2HolidayCode
        {"driver": "GV17", "value": 0, "uom": 56},  # Next2HolidayDays
        {"driver": "GV18", "value": 0, "uom": 25},  # Next3HolidayCode
        {"driver": "GV19", "value": 0, "uom": 56},  # Next3HolidayDays
    ]

    commands = {
        "QUERY":   lambda self, cmd=None: self.poll("shortPoll"),
        "REFRESH": lambda self, cmd=None: self.poll("shortPoll"),
    }

    def __init__(self, polyglot, primary, address, name):
        super().__init__(polyglot, primary, address, name)
        self.poly = polyglot
        self.name = name
        self.address = address
        self.primary = primary

        # Configuration -- populated from CUSTOMPARAMS.
        # Defaults below match Toms River, NJ / Diaspora.
        self.zip_code: str = "08753"
        self.israel: bool = False
        self.candle_min: int = 18
        self.havdalah_min: int = 60  # minutes after sunset (0 = tzeit)

        # Param storage container.
        self.Parameters = Custom(polyglot, "customparams")

        # Subscribe to events BEFORE calling ready().
        polyglot.subscribe(polyglot.START, self.start, address)
        polyglot.subscribe(polyglot.CUSTOMPARAMS, self.parameter_handler)
        polyglot.subscribe(polyglot.POLL, self.poll)
        polyglot.subscribe(polyglot.STOP, self.stop)

        polyglot.ready()
        polyglot.addNode(self, conn_status="ST")

    # ------------------------------------------------------------------
    # PG3 lifecycle handlers
    # ------------------------------------------------------------------

    def start(self):
        """Called once when the node is fully added to PG3."""
        LOGGER.info("Jewish Calendar node server starting")
        self.poly.setCustomParamsDoc()
        self.poly.updateProfile()

        # Seed default params if user hasn't entered any yet.
        defaults = {
            "zip":         "08753",
            "israel":      "false",
            "candle_min":  "18",
            "havdalah_min": "60",
        }
        any_set = False
        for k, v in defaults.items():
            if self.Parameters.get(k) is None:
                self.Parameters[k] = v
                any_set = True
        if any_set:
            LOGGER.info("Seeded default custom params; user can override in UI.")

        # Tell IoX we're running.
        self.setDriver("ST", 1, report=True, forceReport=True)

        # Initial poll so the user sees data immediately.
        try:
            self.poll("shortPoll")
        except Exception as e:  # noqa: BLE001
            LOGGER.exception("Initial poll failed: %s", e)

    def parameter_handler(self, params):
        """Called when the user changes Custom Parameters in the PG3 UI."""
        self.Parameters.load(params)

        # Validate & cache.
        zip_code = (self.Parameters.get("zip") or "08753").strip()
        israel_str = str(self.Parameters.get("israel") or "false").strip().lower()
        candle_min_str = str(self.Parameters.get("candle_min") or "18").strip()
        havdalah_min_str = str(self.Parameters.get("havdalah_min") or "0").strip()

        try:
            candle_min = int(candle_min_str)
        except ValueError:
            LOGGER.warning("candle_min %r is not an int, using 18", candle_min_str)
            candle_min = 18
        try:
            havdalah_min = int(havdalah_min_str)
        except ValueError:
            LOGGER.warning("havdalah_min %r is not an int, using 0 (tzeit)",
                           havdalah_min_str)
            havdalah_min = 0

        israel = israel_str in ("true", "1", "yes", "on")

        if (zip_code != self.zip_code or israel != self.israel
                or candle_min != self.candle_min or havdalah_min != self.havdalah_min):
            LOGGER.info("Config changed: zip=%s israel=%s candle_min=%d havdalah_min=%d",
                        zip_code, israel, candle_min, havdalah_min)
            self.zip_code = zip_code
            self.israel = israel
            self.candle_min = candle_min
            self.havdalah_min = havdalah_min
            # Re-poll with new config.
            try:
                self.poll("shortPoll")
            except Exception as e:  # noqa: BLE001
                LOGGER.exception("Poll after config change failed: %s", e)

    def stop(self):
        LOGGER.info("Jewish Calendar node server stopping")
        try:
            self.setDriver("ST", 0, report=True, forceReport=True)
        except Exception:  # noqa: BLE001
            pass
        self.poly.stop()

    # ------------------------------------------------------------------
    # Polling -- where the real work happens
    # ------------------------------------------------------------------

    def poll(self, polltype):
        """PG3 calls this on shortPoll and longPoll. We only care about shortPoll."""
        if "shortPoll" not in polltype:
            return

        now_local = datetime.now().astimezone()  # tz-aware local time

        # Pull a 180-day window so next-holiday detection has enough data.
        start = now_local.date() - timedelta(days=1)
        end = now_local.date() + timedelta(days=180)

        try:
            data = hebcal_logic.fetch_hebcal(
                self.zip_code, self.israel, self.candle_min,
                self.havdalah_min, start, end
            )
        except Exception as e:  # noqa: BLE001
            LOGGER.error("Hebcal fetch failed: %s", e)
            self.poly.Notices["hebcal"] = (
                "Failed to fetch Hebcal data: {}. Will retry next poll.".format(e)
            )
            return

        self.poly.Notices.delete("hebcal")
        items = data.get("items", [])
        LOGGER.debug("Hebcal returned %d items for %s..%s", len(items), start, end)

        status = hebcal_logic.compute_status(items, now_local)
        nxt = hebcal_logic.next_holidays(items, now_local, count=3)
        status.next1_code, status.next1_days = nxt[0]
        status.next2_code, status.next2_days = nxt[1]
        status.next3_code, status.next3_days = nxt[2]

        # Push every driver. setDriver with report=True is a no-op on the
        # wire when the value hasn't changed, so this is cheap.
        self._update_drivers(status)

    def _update_drivers(self, s: "hebcal_logic.Status") -> None:
        mapping = [
            ("GV0",  s.is_shabbos),
            ("GV1",  s.is_yomtov),
            ("GV2",  s.is_erev_yomtov),
            ("GV3",  s.is_cholhamoed),
            ("GV4",  s.is_fast),
            ("GV5",  s.is_chanukah),
            ("GV6",  s.chanukah_candle),
            ("GV7",  s.is_rosh_chodesh),
            ("GV8",  s.is_assur),
            ("GV9",  s.mins_to_candle),
            ("GV10", s.mins_to_havdalah),
            ("GV11", s.hdom),
            ("GV12", s.hmonth),
            ("GV13", s.holiday_code),
            ("GV14", s.next1_code),
            ("GV15", s.next1_days),
            ("GV16", s.next2_code),
            ("GV17", s.next2_days),
            ("GV18", s.next3_code),
            ("GV19", s.next3_days),
        ]
        for driver, value in mapping:
            try:
                self.setDriver(driver, int(value), report=True)
            except Exception as e:  # noqa: BLE001
                LOGGER.warning("setDriver(%s, %s) failed: %s", driver, value, e)
