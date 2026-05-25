# Jewish Calendar — Polyglot v3 (PG3x) Plugin for EISY

A PG3x node server that exposes current Jewish-calendar status as a single
**Jewish Calendar** node in EISY's device tree, with 14 drivers covering:
Shabbos, Yom Tov, Erev Yom Tov, Chol Hamoed, fast days, Chanukah (with
candle count), Rosh Chodesh, a "melacha forbidden" composite flag,
minutes-until-next-candle-lighting, minutes-until-next-havdalah, Hebrew
day-of-month, Hebrew month, and a numeric holiday code.

Calendar and zmanim data is fetched from [hebcal.com](https://www.hebcal.com)
once per minute, so candle-lighting and havdalah times are accurate for
your ZIP code.

Tested for EISY running **PG3x 3.1.25+**. Older PG3x releases (3.1.23 and
earlier) had bugs that may prevent custom plugins from installing — if
you're below 3.1.25, upgrade packages on your EISY first.

## What this looks like in EISY

After install, you get a new node in your device tree:

```
EISY
├─ My Lighting
├─ My Sensors
├─ ...
└─ Jewish Calendar          ← this plugin
       Shabbos:                  False
       Yom Tov:                  False
       Erev Yom Tov:             False
       Chol HaMoed:              False
       Fast Day:                 False
       Chanukah:                 False
       Chanukah Candle:          0
       Rosh Chodesh:             False
       Melacha Forbidden:        False
       Minutes to Candle Lighting: -1
       Minutes to Havdalah:      -1
       Hebrew Day of Month:      4
       Hebrew Month:             3
       Holiday Code:             None
```

You reference these directly in IoX programs:

```
If
    'Jewish Calendar' / Shabbos is True
Then
    Set Scene 'Shabbos Lights' On
```

No more `$IsShabbos` variable indirection.

## Installation on EISY + PG3x

Unlike PG3 on Polisy, **PG3x does not have a symlink (`SYM://`) install
option** and does not have a one-click "Local Development" install. Every
custom plugin on PG3x is installed by publishing to your **Local store**
and then installing from that store. The flow is:

1. Get the files into a git repo (either on the EISY itself, or on GitHub).
2. In PG3x → Developer menu, submit a new entry to your **Local** store
   pointing at the repo.
3. In PG3x → Plugin Store, switch to the Local store and install it.
4. Configure custom parameters in the plugin's detail page.

Detailed steps below.

### Prerequisites

- EISY with PG3x 3.1.25 or newer (check **System → About** in the PG3x
  dashboard).
- An ISY Portal account linked to your EISY. (Required to see the
  "Developer" menu in PG3x — it only appears when you're signed in with
  Portal credentials, not just the local admin password.)
- **Development packages installed on the EISY** — check Admin Console
  for the package list, or `sudo pkg install git` from ssh if `git` is
  missing.

### Step 1 — Get the files into a git repository

The simplest path is to put the repo directly on the EISY:

```bash
ssh admin@<eisy-ip>            # password is your IoX admin password
cd /home/admin
mkdir udi-jewish-calendar-poly
```

Copy the contents of this folder (everything in `udi-jewish-calendar-poly/`
from the bundle) into `/home/admin/udi-jewish-calendar-poly/` — via `scp`
from your workstation:

```bash
# from your workstation
scp -r udi-jewish-calendar-poly/* admin@<eisy-ip>:/home/admin/udi-jewish-calendar-poly/
```

Then turn it into a git repo on the EISY:

```bash
ssh admin@<eisy-ip>
cd /home/admin/udi-jewish-calendar-poly
git init
git add .
git commit -m "Initial commit"
```

(Optional but recommended: push to a private GitHub repo as backup.
PG3x can install equally well from a public GitHub URL — `git clone`-able
without authentication — if you prefer that path.)

### Step 2 — Publish to your Local store

1. Open the PG3x dashboard in your browser: `https://<eisy-ip>:3000`
   (you can also click the **PG3x** tile in eisy-ui).
2. Sign in with your IoX admin credentials. (As of recent PG3x versions
   the password is synced with the Admin Console password — if you've
   changed it there, use the new one.)
3. Make sure you're signed in with your ISY Portal account. You should
   see a **Developer** item in the left menu. If you don't, sign in via
   the Portal link first.
4. **Developer → Add new node server**. Fill in the form:

   | Field                 | Value                                        |
   | --------------------- | -------------------------------------------- |
   | Name                  | `JewishCal` (≤14 chars, no spaces)           |
   | Author                | Your name                                    |
   | Language              | Python                                       |
   | Executable Name       | `jewishcal-poly.py`                          |
   | Documentation         | Any URL (placeholder like https://hebcal.com is fine) |
   | Link to License       | URL to a LICENSE file (the `LICENSE` in this repo works if you push to GitHub) |
   | Short Poll (seconds)  | `60`                                         |
   | Long Poll (seconds)   | `3600`                                       |
   | Profile Version       | `1.0.0`                                      |
   | Install Script        | `install.sh`                                 |
   | Status                | Active                                       |
   | Initial Log level     | Info                                         |
   | Works on eisy         | ✓ checked                                    |
   | Description           | "Jewish calendar status as drivers"          |
   | Custom Parameters     | `{"zip":"08753","israel":"false","candle_min":"18","havdalah_min":"0"}` |
   | **Select Store**      | **Local** ← important                        |

5. Click **Add Purchase Option** and fill in:

   | Field            | Value                                            |
   | ---------------- | ------------------------------------------------ |
   | Version          | `1.0.0`                                          |
   | Edition          | Free                                             |
   | Option Type      | Perpetual                                        |
   | Cost             | `0`                                              |
   | Installation URL | `/home/admin/udi-jewish-calendar-poly`           |
   |                  | (or a `https://github.com/...` URL for a public repo) |

6. Click **Submit to NS Store**. You should get a "submission successful"
   confirmation.

### Step 3 — Install from the Local store

1. **CLOSE Admin Console first** if it's open — PG3x and Admin Console
   step on each other when plugins are being added.
2. In PG3x → **Plugin Store** (also called Node Server Store in older
   builds), look for a store-selector dropdown and switch from
   **Production** to **Local**.
3. Click **Refresh Store**.
4. You should see your **JewishCal** entry. Click **Install**.
5. PG3x will `git clone` the repo, run `install.sh`, and start the node
   server. You'll see progress messages.

If the install fails, see Troubleshooting below.

### Step 4 — Configure parameters

1. In PG3x, click your new **JewishCal** node server in the left sidebar.
2. Go to **Configuration → Custom Parameters**.
3. The four defaults should already be there (`zip=08753`, `israel=false`,
   `candle_min=18`, `havdalah_min=0`). Adjust if your location differs
   from Toms River, NJ.
4. Click **Save**. The node server re-polls immediately.

### Step 5 — Verify in EISY

1. **Open Admin Console** (now that PG3x setup is done).
2. In the device tree, expand the PG3x node server group.
3. You should see a **Jewish Calendar** node with the 14 drivers
   populated.
4. To force a refresh on demand, right-click the node and choose
   **Query**.

## Iterating on the plugin

When you change the Python files or profile XML:

```bash
ssh admin@<eisy-ip>
cd /home/admin/udi-jewish-calendar-poly
# edit files
git add .
git commit -m "what changed"
```

Then in PG3x:

1. Close Admin Console.
2. Plugin Store → Local → JewishCal → **Reinstall**.

PG3x re-clones the repo and restarts the node server. The reinstall
button is the PG3x equivalent of PG3's `SYM://` symlink workflow — there
is no live-reload of source files, you have to reinstall on every change.

If you set up Samba to share `/var/polyglot/pg3/ns` to your Windows
desktop, you can technically edit installed files in place to shortcut
this — see the UDI wiki's
[Testing and debugging node servers](https://wiki.universal-devices.com/Testing_and_debugging_node_servers)
page for the permission-fix steps, which are required on PG3x.

## Logs

PG3x writes three log streams worth knowing about:

| File                                                    | What's in it                                 |
| ------------------------------------------------------- | -------------------------------------------- |
| `/var/polyglot/pg3/pg3-current.log`                     | PG3x core. Install errors, plugin lifecycle. |
| `/var/udx/logs/pg3_helper.log`                          | UDX helper. Lower-level plugin add/start.    |
| `/var/polyglot/pg3/ns/<uuid_slot>/logs/debug.log`       | Your plugin's own log. Most useful.          |

Tail your plugin's log while developing:

```bash
ssh admin@<eisy-ip>
sudo tail -f /var/polyglot/pg3/ns/*/logs/debug.log
```

(The `*` is fine if you only have one running plugin; otherwise find the
specific UUID-slot directory under `/var/polyglot/pg3/ns/`.)

All three logs are also viewable through the PG3x dashboard — click your
plugin, then the **Log** tab.

## Writing IoX programs against the node

Each driver is just a status value you can reference like any other ISY
node status. See `POLYGLOT_CONFIG.md` for examples (Shabbos scene,
candle-lighting countdown notification, disabling motion programs on
Shabbos/Yom Tov, Yom Kippur-specific behavior).

A useful pattern: write one program per logical scenario, condition it
on the relevant calendar driver, and let IoX automatically re-evaluate
when the driver changes. State changes propagate the moment the next
poll completes, which is up to 60 seconds after the actual transition.
If you need sub-minute precision (e.g. "exactly at candle-lighting"),
use the `Minutes to Candle Lighting` driver and trigger on it equaling 0
or 1.

## File layout

```
udi-jewish-calendar-poly/
├── jewishcal-poly.py          # entry point (run by PG3x)
├── server.json                # plugin manifest
├── install.sh                 # runs on install
├── requirements.txt           # Python deps
├── POLYGLOT_CONFIG.md         # in-UI config help
├── LICENSE                    # MIT
├── README.md                  # this file
├── nodes/
│   ├── __init__.py
│   ├── controller.py          # JewishCalendarController class
│   └── hebcal_logic.py        # Hebcal fetch + status computation
└── profile/
    ├── nodedef/
    │   └── nodedef.xml        # node type + drivers + commands
    ├── editor/
    │   └── editor.xml         # value ranges and UOMs
    └── nls/
        └── en_us.txt          # display labels
```

## Troubleshooting

**"Developer" menu doesn't appear in PG3x**
You're signed in with the local admin password but not with your ISY
Portal account. Sign in via the Portal link. If you don't have a Portal
account, register at <https://my.isy.io> (free trial is fine).

**Install fails with a Python error in `install.sh`**
SSH in and run `install.sh` manually to see the full output:

```bash
cd /var/polyglot/pg3/ns/<your_slot>
sudo -u polyglot ./install.sh
```

Most common cause is `udi_interface` being missing on a fresh install.
Run `pip3 install --user udi_interface` and retry.

**Plugin installs but immediately shows "Disconnected"**
Look at the plugin's `debug.log` for a Python traceback. Common causes:
syntax error in `nodes/controller.py`, a typo in `customparams`, or the
EISY can't reach hebcal.com. Verify networking with
`curl -I https://www.hebcal.com/` from an EISY ssh session.

**Drivers all show 0 / -1**
The plugin can't fetch from Hebcal. Check the log for "Hebcal fetch
failed". Wrong ZIP code or no internet are the usual causes. The plugin
also shows the error as a notice in the PG3x dashboard.

**Times look wrong**
Verify the EISY's system time and time zone are correct (`date` from
ssh). Hebcal returns times in the location's local zone; the plugin
compares against EISY's local time.

**Wrong holiday detected / "Holiday Code" stays at 0 during a holiday**
Hebcal's title strings are matched as substrings. If a holiday with an
unusual transliteration doesn't get a code, edit
`nodes/hebcal_logic.py` — specifically `HOLIDAY_CODES` and
`HOLIDAY_PATTERNS` — commit, and reinstall the plugin.

**Admin Console doesn't show the new node**
This is almost always because Admin Console was open during install.
Close it completely and reopen — IoX only refreshes plugin nodes on
Admin Console load.

**"Auto-logout due to slow response time from PG3x"**
A known PG3x quirk after an EISY reboot. Wait 2–3 minutes for PG3x to
fully come up, then sign in again.

## A note on PG3 vs PG3x

If you're reading older UDI documentation, note:

- **PG3** = Polyglot v3 on **Polisy** (older hardware).
- **PG3x** = Polyglot v3 on **EISY** (current hardware).

Both speak the same plugin API — code that runs on one runs on the
other. The differences are in the install workflow:

- PG3 supports `SYM://` symlink installs for in-place development.
  PG3x does not — every change needs a reinstall.
- The default install path on both is `/var/polyglot/pg3/ns/<slot>/`.
- PG3x's `/var/udx/logs/pg3_helper.log` is unique to EISY — that's where
  the UDX helper that handles plugin lifecycle logs.

This plugin's code is identical in either case. Only the install steps
above differ.
