#!/usr/bin/env python3
"""
udi-jewish-calendar-poly
Polyglot v3 plugin that exposes current Jewish-calendar status (Shabbos,
Yom Tov, Chol Hamoed, fasts, Chanukah, Rosh Chodesh, candle-lighting
countdown, etc.) as drivers on a single controller node in EISY.

Calendar data is fetched from hebcal.com's REST API.
"""

import sys
import udi_interface

from nodes.controller import JewishCalendarController

LOGGER = udi_interface.LOGGER

if __name__ == "__main__":
    try:
        polyglot = udi_interface.Interface([])
        polyglot.start({"version": "1.0.0", "requestId": True})

        # Create the single controller node. PG3 will recreate it from the
        # database after the first install.
        JewishCalendarController(polyglot, "jcal", "jcal", "Jewish Calendar")

        polyglot.runForever()
    except (KeyboardInterrupt, SystemExit):
        LOGGER.warning("Received interrupt; exiting.")
        sys.exit(0)
    except Exception as e:
        LOGGER.exception("Unhandled exception in main: %s", e)
        sys.exit(1)
