#!/bin/bash
# install.sh -- runs once when PG3 installs this node server.
# Installs Python dependencies. udi_interface is normally already present
# on EISY/Polisy but installing is harmless.

set -e

# Use the same Python that PG3 will run the plugin with.
PYTHON="${PYTHON:-python3}"

if [ -f requirements.txt ]; then
    "$PYTHON" -m pip install --user --upgrade -r requirements.txt
fi

echo "udi-jewish-calendar-poly installation complete."
