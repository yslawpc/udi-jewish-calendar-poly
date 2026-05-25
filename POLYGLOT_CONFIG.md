# Jewish Calendar Node Server

This node server exposes current Jewish-calendar status to EISY as drivers
on a single node called **Jewish Calendar**. Use these drivers as
conditions in your IoX programs (e.g. "If Shabbos is True, then...").

Calendar data is fetched once per minute (shortPoll) from
[hebcal.com](https://www.hebcal.com), which handles all Hebrew-calendar math
and location-specific candle-lighting / havdalah times.

## Custom Parameters

| Key            | Default | Description                                                                                                     |
| -------------- | ------- | --------------------------------------------------------------------------------------------------------------- |
| `zip`          | `08753` | US ZIP code for candle-lighting and havdalah calculation. Toms River, NJ by default.                            |
| `israel`       | `false` | `true` for Israel holiday schedule (1-day Yom Tov), `false` for Diaspora (2-day Yom Tov). Toms River = Diaspora. |
| `candle_min`   | `18`    | Minutes before sunset for candle-lighting. Typical: 18 (standard), 40 (Yerushalayim), 30 (Haifa).               |
| `havdalah_min` | `0`     | `0` = tzeit hakochavim (3 stars, ~50 min after sunset). Or a number of minutes after sunset (42, 50, 72).        |

After editing parameters in the UI, click **Save**. The node server will
re-poll immediately and update all drivers.

## Drivers exposed on the Jewish Calendar node

| Driver | Name                       | Meaning                                                                       |
| ------ | -------------------------- | ----------------------------------------------------------------------------- |
| `ST`   | Node Server Status         | 1 = running, 0 = stopped                                                      |
| `GV0`  | Shabbos                    | 1 from candle-lighting Friday until havdalah Saturday                          |
| `GV1`  | Yom Tov                    | 1 during Yom Tov (incl. 2nd day in Diaspora)                                  |
| `GV2`  | Erev Yom Tov               | 1 on the civil day a Yom Tov begins                                            |
| `GV3`  | Chol HaMoed                | 1 during Chol Hamoed Sukkos / Pesach                                           |
| `GV4`  | Fast Day                   | 1 on any fast day                                                              |
| `GV5`  | Chanukah                   | 1 on each of the 8 days                                                        |
| `GV6`  | Chanukah Candle            | 0-8: candles to light tonight                                                  |
| `GV7`  | Rosh Chodesh               | 1 on Rosh Chodesh                                                              |
| `GV8`  | Melacha Forbidden          | 1 if Shabbos OR Yom Tov (convenience flag)                                     |
| `GV9`  | Minutes to Candle Lighting | -1 if none in next 24h, else minutes remaining                                 |
| `GV10` | Minutes to Havdalah        | -1 if none in next 24h, else minutes remaining                                 |
| `GV11` | Hebrew Day of Month        | 1-30                                                                           |
| `GV12` | Hebrew Month               | 1=Nisan, 2=Iyar, 3=Sivan, 4=Tammuz, 5=Av, 6=Elul, 7=Tishrei, 8=Cheshvan, 9=Kislev, 10=Tevet, 11=Shvat, 12=Adar (or Adar I), 13=Adar II |
| `GV13` | Holiday Code               | Numeric ID for the current holiday; UI shows the name                          |

## Example IoX Programs

**Shabbos lights**

```
If
    'Jewish Calendar / Shabbos' is True
Then
    Set 'Shabbos Lights' Scene On
Else
    Set 'Shabbos Lights' Scene Off
```

**10-minute warning before candle-lighting**

```
If
    'Jewish Calendar / Minutes to Candle Lighting' is 10
Then
    Send Notification 'Candle lighting in 10 minutes'
```

**Disable hallway motion on Shabbos and Yom Tov**

```
If
    'Jewish Calendar / Melacha Forbidden' is True
Then
    Disable Program 'Hallway Motion'
Else
    Enable Program 'Hallway Motion'
```

**Yom Kippur-specific behavior**

```
If
    'Jewish Calendar / Holiday Code' is 2
Then
    Set 'House' Scene Off
```

Holiday codes: 1 Rosh Hashana, 2 Yom Kippur, 3 Sukkot, 4 Shmini Atzeret,
5 Simchat Torah, 6 Chanukah, 11 Pesach, 17 Shavuot, 19 Tish'a B'Av — see
full list in the node server source.
