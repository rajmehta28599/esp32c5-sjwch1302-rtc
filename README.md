# ESP32-C5 DS1302 RTC Test Bench: SJWCH1302 vs DS1302Z+, Drift, ppm and Crystal Load

[![MCU: ESP32-C5](https://img.shields.io/badge/MCU-ESP32--C5-e7352c)](https://www.espressif.com/en/products/socs/esp32-c5)
[![ESP-IDF v6.1](https://img.shields.io/badge/ESP--IDF-v6.1-blue)](firmware/RTC_Test_IDF/)
[![Arduino-ESP32 3.3](https://img.shields.io/badge/Arduino--ESP32-3.3-00979d)](firmware/RTC_Bench/)
[![RTC: DS1302 / SJWCH1302](https://img.shields.io/badge/RTC-DS1302%20%2F%20SJWCH1302-555)](docs/HARDWARE.md)
[![Measured drift: −77.4 ppm over 41 days](https://img.shields.io/badge/measured%20drift-%E2%88%9277.4%20ppm%20over%2041%20days-orange)](results/RESULTS.md#9-41-days-on-one-u-m)
[![Latest tag](https://img.shields.io/github/v/tag/rajmehta28599/esp32c5-sjwch1302-rtc?label=release)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Bench firmware and measured results for a **DS1302-compatible RTC
(SJWCH1302Q-W)** with a **32.768 kHz crystal (3215, ±20 ppm, CL 12.5 pF)** on
an **ESP32-C5**. Arduino-ESP32 and ESP-IDF v6.1 firmware, a DS1302 driver for
both, and Python scripts that log the RTC against an NTP-synced PC clock.

The firmware runs the board as an offline clock and adds tools to qualify the
RTC and crystal. It measures the RTC rate against the ESP32 crystal and NTP to
fractions of a ppm, and checks the chip against the DS1302 datasheet. The
bench ran one 41-day accuracy test and ends with a
[comparison against the DS1302Z+](#conclusion-sjwch1302q-w-vs-ds1302z).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/drift-41d-dark.svg">
  <img alt="RTC minus PC clock over 41 days: the measured SJWCH1302Q-W points fall on a straight line at −77.4 ppm and end at −274 s, below the ±20 ppm crystal tolerance band; a DS1302Z+ with this board's 12.5 pF crystal would run fast, +66 to +122 ppm (calculated)" src="docs/images/drift-41d-light.svg">
</picture>

*41 days on one time set (`U`), against the NTP-disciplined PC clock, one
point per logged hour (millisecond resolution). Blue is measured; the grey and
orange bands are calculated for a DS1302Z+. Regenerate with
`scripts/plot_drift.py`.*

**Contents:** [Conclusion](#conclusion-sjwch1302q-w-vs-ds1302z) ·
[Results](#results-on-the-reference-board) · [How it is measured](#how-it-is-measured) ·
[Quick start](#quick-start) · [Daily log](#daily-log) ·
[Commands](#commands) · [Repository](#repository) ·
[Share your result](#share-your-result) · Docs:
[hardware](docs/HARDWARE.md), [benchmark method](docs/BENCHMARK.md),
[developer guide](docs/DEVELOPER.md), [all results](results/RESULTS.md)

## Conclusion: SJWCH1302Q-W vs DS1302Z+

| | DS1302Z+ | SJWCH1302Q-W (this board) |
|---|---|---|
| Datasheet | full (Analog Devices / Maxim, REV 3/15) | none found; supplier listing only |
| Protocol, registers, calendar, write protect, burst | DS1302 | **identical** (measured) |
| Battery-backed RAM | 31 bytes | **30 usable**: byte 8 mirrors byte 7 (measured) |
| Crystal the oscillator is designed for | 6 pF | not published; behaves like **≈ 31 pF** (calculated from measured) |
| Rate with this board's 12.5 pF crystal | +66 to +122 ppm, fast (calculated) | **−77.37 ppm, slow (measured, 41 days)** |
| Error after 41 days with this crystal | +234 to +432 s (calculated) | **−274.15 s (measured)** |
| Error after 41 days, crystal matched | within ±71 s (calculated, ±20 ppm crystal) | not known: the load it needs is not published |
| Timekeeping on the backup cell | specified (0.3 µA max at 2.0 V) | works, same rate (measured); current not measured |

**Verdict.** The SJWCH1302Q-W is a working DS1302 replacement in function,
apart from RAM byte 8. It is **not** a drop-in for accuracy: with the crystal
on this board it loses 6.7 s a day, and the rate stayed within −76.4 to
−78.0 ppm from 27 h to 41 days. Because the error is that stable, one
firmware constant fixes it at room temperature: a correction taken from the
first 27 h would have left **+1.8 s after 41 days** (calculated from the
measured points). A DS1302Z+ would need a 6 pF crystal to meet ±20 ppm.
Details: [docs/HARDWARE.md](docs/HARDWARE.md#verdict), every number with
its source: [results/RESULTS.md](results/RESULTS.md).

## Results on the reference board

| Test | Result |
|---|---|
| RTC accuracy (27 h vs NTP, ms readout) | **−78.0 ± 1.1 ppm, −6.74 s/day: FAIL** (crystal limit ±20 ppm) |
| RTC accuracy (68 h vs NTP-disciplined PC clock, 11 hourly points) | **−76.4 ppm, −6.60 s/day** (least-squares; rms residual 24 ms): **FAIL** |
| RTC accuracy (41 days on one `U`, vs NTP-disciplined PC clock, 22 hourly points) | **−274.15 s after 982.75 h: −77.37 ppm (fit), −6.69 s/day: FAIL** (a matched DS1302Z+ would be within ±71 s, calculated) |
| Timekeeping on the backup cell (17.2 h and 72.9 h unplugged) | kept running: −76.6 ppm and −76.7 ppm across the windows, CH = 0 after; no seconds lost |
| Ticks (timed seconds, offline and under WiFi TX) | 0 missed; offline jitter 21 µs rms, 38 µs max |
| WiFi RF stress effect on rate | +1.2 ppm (limit ±2): no measurable effect |
| Oscillator start-up after halt | 103–115 ms (5 runs; datasheet: < 1 s) |
| Calendar rollovers (leap years, month ends, 12 h, 99→00) | 10/10 pass |
| Countdown reset on seconds write / time restore | +29 µs |
| Write protect, register map, trickle default (0x5C) | DS1302-identical |
| Battery-backed RAM | **30 usable bytes, not 31: RAM 8 reads RAM 7, writes to it are lost** |
| Bus (6200 RAM ops, 6000 clock reads, offline and RF) | clean except RAM 8 |

The slow clock is consistent with **2–4× too much load capacitance on the
crystal** (calculated). A genuine DS1302 with the same crystal would run fast.
See [docs/HARDWARE.md](docs/HARDWARE.md) for the analysis, the DS1302Z+
comparison table and recommendations, and [results/RESULTS.md](results/RESULTS.md)
for every number with its source.

A side finding: on Arduino-ESP32 3.3.x, `pinMode()` on ESP32-C5 GPIO0..6
takes **12.2 ms**, because `gpio_config()` calls `rtc_gpio_deinit()`. A
DS1302 driver that flips the IO line with `pinMode()` (such as ErriezDS1302)
blocks ~24.5 ms per transfer. This repo's driver uses `gpio_set_direction()`
and needs 75 µs per register read.

## How it is measured

```mermaid
flowchart TB
  subgraph BOARD["Board under test"]
    RTC["SJWCH1302Q-W + 32.768 kHz crystal"] -- "3-wire bus, polled every 100 ms" --> ESP["ESP32-C5 test firmware"]
  end
  subgraph HOST["PC"]
    PC["PC clock"] --> LOG["scripts/serial_log.py: host time on every line"]
    LOG --> RAW["logs/rtc_YYYY-MM-DD.log"]
    RAW --> SUM["scripts/daily_summary.py"]
    SUM --> CSV["results/daily/hourly.csv, DAILY.md"]
    CSV --> PLOT["scripts/plot_drift.py: charts"]
  end
  NTP["NTP servers"] -- "chrony" --> PC
  ESP -- "USB serial: one [RTC ] line per RTC second" --> LOG
  ESP -. "WiFi, only for U and C" .-> NTP
```

`U` sets the RTC from NTP once. After that the board runs offline, and every
hour the summary keeps the RTC line that arrived closest to the RTC second
edge, so each point is RTC − PC to a few ms. The rate is the slope of those
points. Method and limits: [docs/BENCHMARK.md](docs/BENCHMARK.md).

## Use this repo if

- your **DS1302 runs slow or fast** and you want the error in ppm and s/day,
  not a guess;
- you are bringing up a **DS1302 or a DS1302 clone (SJWCH1302)** on an
  **ESP32-C5** (or another ESP32) with Arduino or ESP-IDF;
- you need to check a **32.768 kHz crystal's load capacitance** against the RTC
  chip's internal load;
- `pinMode()` is **unexpectedly slow on ESP32-C5 GPIO0..6** and stalls a
  bit-banged driver;
- you want a **long-running RTC drift log** (hourly RTC − NTP points, daily
  summary) without WiFi on the board.

## Quick start

**You need**

- An ESP32-C5 board with a DS1302 or DS1302-compatible RTC, a 32.768 kHz
  crystal and a backup cell, wired CE → GPIO0, I/O → GPIO4, SCLK → GPIO5
  ([wiring diagram](docs/HARDWARE.md#wiring)). Other pins: change
  `RTC_*_PIN` in `RTC_Bench.ino` or `DS1302_*_PIN` in
  `firmware/RTC_Test_IDF/main/main.c`.
- **One** of: [arduino-cli](https://arduino.github.io/arduino-cli/) or the
  Arduino IDE with the **esp32 core 3.3.x** (Boards Manager), or
  **ESP-IDF v6.1**. No extra Arduino libraries: the DS1302 driver is in
  this repo.
- For the logger and charts only: Python 3.8+ and
  `pip install -r requirements.txt`.
- A 2.4/5 GHz WiFi network, used only by `U` and `C` for NTP.

```bash
git clone https://github.com/rajmehta28599/esp32c5-sjwch1302-rtc.git
cd esp32c5-sjwch1302-rtc
cp firmware/RTC_Bench/credentials_example.h firmware/RTC_Bench/credentials.h
# edit WIFI_SSID / WIFI_PASS (used only for NTP)
scripts/build.sh /dev/ttyACM0              # build + flash (arduino-cli)
arduino-cli monitor -p /dev/ttyACM0 --config baudrate=115200
```

Arduino IDE: open `firmware/RTC_Bench/RTC_Bench.ino`, board *ESP32C5 Dev
Module*, **USB CDC On Boot: Disabled**, upload, Serial Monitor at 115200.

### ESP-IDF version

`firmware/RTC_Test_IDF/` is a plain RTC test for **ESP-IDF v6.1** (no
Arduino). It prints the RTC time once per second and keeps the last-update
record in the same RTC RAM bytes as the Arduino firmware. It has the commands
`U` (set from NTP), `C` (drift check, 1 s resolution), `R` (register/RAM dump),
`L` (last update) and `H` (help). Type the letter, then Enter: a command is one
letter alone on a line, and longer lines are ignored. The benchmark suites are
in the Arduino firmware only.

```bash
cd firmware/RTC_Test_IDF
cp sdkconfig.defaults.local.example sdkconfig.defaults.local   # set WiFi (or use idf.py menuconfig > RTC test)
idf.py build
idf.py -p /dev/ttyACM0 flash monitor                           # Ctrl+] exits the monitor
```

Close any other serial monitor first: only one program can open the port.

## Daily log

A long-running comparison of the RTC against the PC clock (NTP-disciplined),
with no WiFi on the board and no `U`. Works with either firmware.

```bash
mkdir -p logs
PORT=/dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_XX:XX:XX:XX:XX:XX-if00
setsid nohup python3 scripts/serial_log.py "$PORT" logs logs/cmd.txt \
    --summary results/daily > logs/serial_log.out 2>&1 < /dev/null &
tail -f logs/rtc_$(date +%F).log      # watch
echo C > logs/cmd.txt                 # send a command to the board
pkill -f scripts/serial_log.py        # stop
```

Use the `/dev/serial/by-id/` path (`ls /dev/serial/by-id/`), not `/dev/ttyACMn`.
If the board is unplugged and comes back, or another ESP32 is plugged in, the
`ttyACM` number can change; the by-id path follows this board, and the logger
reopens it when it returns. The logger stops while the PC sleeps, so turn off
suspend for long runs.

- `logs/rtc_YYYY-MM-DD.log`: every serial line with the host time, one file
  per day (git-ignored: it contains network details).
- `results/daily/DAILY.md`: one row per day: RTC lines, time jumps, `[RTC*]`
  flags, read errors, ESP32 boots, USB drops, RTC − PC, the drift rate that day and since
  the last `U`. `hourly.csv` has one RTC − PC point per hour, and
  `manual_checks.csv` collects `C` results. Rebuilt every hour by the logger,
  or by hand with `scripts/daily_summary.py`.

RTC − PC per hour comes from the `[RTC ]` print that arrived closest to the
RTC second edge, which is good to a few ms. Over a day that resolves the rate
to better than 0.1 ppm. Check the PC clock with `chronyc tracking`.

Draw the charts from `hourly.csv` and the crystal datasheet (needs matplotlib):

```bash
scripts/plot_drift.py --name drift-41d --days --compare --no-gap-shade \
    --exclude "03/11/2026 10:00" --social   # 41-day run + DS1302Z+ bands, social card
scripts/plot_drift.py --u "27/10/2026 16:13:40" --name drift-68h \
    --gap "USB unplugged
(backup cell only)" --gap "no log
(USB drop, PC reboot)"                      # first 68 h run
scripts/plot_load.py                        # rate vs crystal load capacitance
```

> **Fixed in 1.4.0 (ESP-IDF test firmware).** On 30/10/2026 a USB hub reset
> re-enumerated the board, and an unrequested `R`, `C`, `U` ran while the
> logger reopened the port, which ended the 68 h run above. The most likely
> cause: the host tty echoes the board's output (`[RTC ] U…`) back for a
> moment before the port is switched to raw mode, and the firmware ran any
> `r`, `c`, `u`, `l` or `h` byte as a command. Since 1.4.0 a command is one
> letter alone on a line, a partial line is dropped after 3 s of silence,
> and the logger opens the port exclusively and ends each command with a
> newline. The Arduino bench firmware still takes single keys: do not leave
> it under a long unattended log.

## Commands

| Key | Action |
|---|---|
| `U` | Set the RTC from NTP, written on the exact UTC second. **The only command that changes the time from the network.** |
| `C` | RTC − UTC to the millisecond, plus drift in ppm since the last `U` (survives power loss) |
| `B` | Benchmark suite, non-destructive, offline + online (~16 min) |
| `D` | Destructive suite: oscillator start-up, calendar rollovers; time restored (~1 min, confirm `Y`) |
| `T` | Bus integrity + RAM alias probe (~2 s) |
| `E` | Bus timing and the `pinMode()` cost on this chip |
| `W` | Keep WiFi on between commands (default: off, offline) |
| `S` | Status and soak counters |
| `R` | Raw register and RAM dump |
| `L` | When the RTC was last updated |
| `X` | Abort a running benchmark |
| `H` | Help |

Normal output, once per second, read only from the RTC:

```
[RTC ] Unix: 1793091390 | IST: 27/10/2026 14:26:30 | Last U: 26/10/2026 11:06:17 (1d 3h 20m ago)
[STAT] up 0d 00:14:35 | WiFi off | heap 219540 (min 111644) | rd_err 0 | jumps 0 | stalls 0 | glitch 0 | die 33.2 C
```

## Repository

```
firmware/RTC_Bench/   Arduino bench sketch, DS1302 driver, credentials template
firmware/RTC_Test_IDF/ ESP-IDF v6.1 RTC test, DS1302 driver in C
scripts/              build/flash, timestamped serial logger, daily summary, charts
docs/HARDWARE.md      wiring, crystal data, DS1302Z+ comparison, load-capacitance analysis
docs/BENCHMARK.md     test method and pass limits
docs/DEVELOPER.md     architecture, design decisions, extending the tests
results/              measured results and logs from the reference board
results/daily/        daily RTC − PC comparison (generated)
docs/images/          drift and load-capacitance charts (light/dark), social card
```

## Share your result

One board is one data point. If you run this bench on another DS1302, a
different clone, or another crystal, open an issue with the
**RTC measurement** template: chip marking, crystal part and CL, hours
logged, and the measured ppm. Results that come with a log are added to a
comparison table here.

Bug reports and pull requests are welcome: fork, branch, and open a pull
request; see [CONTRIBUTING.md](CONTRIBUTING.md) and the
[code of conduct](CODE_OF_CONDUCT.md).

## References

- *DS1302 Trickle-Charge Timekeeping Chip* datasheet, REV 3/15, Analog
  Devices (Maxim Integrated), on the [DS1302 product page](https://www.analog.com/en/products/ds1302.html):
  the DS1302Z+ figures.
- SJK-7L32768KDY2400A8 crystal specification (supplier datasheet): C0, C1,
  CL, ESR, tolerance and temperature coefficient used in the calculations.
- [ESP32-C5](https://www.espressif.com/en/products/socs/esp32-c5),
  [ESP-IDF](https://github.com/espressif/esp-idf) and
  [Arduino-ESP32](https://github.com/espressif/arduino-esp32), Espressif Systems.
- [ErriezDS1302](https://github.com/Erriez/ErriezDS1302): the Arduino DS1302
  library whose `pinMode()` calls show the 12.2 ms cost on ESP32-C5.
- [chrony](https://chrony-project.org/): keeps the reference PC clock on NTP.

To cite this work, use the **Cite this repository** button
([CITATION.cff](CITATION.cff)).

## License

MIT, see [LICENSE](LICENSE).
