# Changelog

## 1.5.1 — 2026-12-10

- Open contribution: `CODE_OF_CONDUCT.md` (Contributor Covenant 2.1), a
  pull-request template, and a fork-branch-PR guide in `CONTRIBUTING.md`.
- Setup: `requirements.txt` for the scripts; README *Quick start* lists what
  you need (board, toolchain, no extra Arduino libraries), `git clone`, and
  where to change the RTC pins.

## 1.5.0 — 2026-12-10

Final results of the reference board and the DS1302Z+ comparison.

- Results: 41 days on one `U`, −274.15 s after 982.75 h, −77.37 ppm by
  least-squares over 22 hourly points (−6.685 s/day), with the run timeline
  and a prediction check: a +78.0 ppm correction from the first 27 h would
  have left +1.80 s after 41 days
  ([results/RESULTS.md §9](results/RESULTS.md#9-41-days-on-one-u-m)).
- Results: 17 days on one `U`, −113.0 s after 407.0 h (−77.2 ppm,
  −6.67 s/day) ([results/RESULTS.md §8](results/RESULTS.md#8-17-days-on-one-u-m)).
- Conclusion SJWCH1302Q-W vs DS1302Z+ in the README and a verdict in
  `docs/HARDWARE.md`; the accuracy comparison now covers 41 days, 30 days and
  a year. DS1302Z+ figures stay datasheet or calculated (no DS1302Z+ was
  measured).
- `scripts/plot_drift.py`: `--name`, `--exclude`, `--days`, `--no-gap-shade`
  and `--compare` (calculated DS1302Z+ bands); stable SVG output. The 68 h
  chart is now `docs/images/drift-68h-*.svg`, the 41-day chart
  `drift-41d-*.svg`.
- `scripts/plot_load.py`: crystal rate against effective load capacitance,
  from the crystal datasheet, with the measured rate (≈ 31 pF effective).
- Diagrams: wiring (`docs/HARDWARE.md`) and measurement chain (README), in
  Mermaid.
- README: references, a release badge; `CITATION.cff`.
- `docs/HARDWARE.md`: the board's supply design range.

## 1.4.0 — 2026-11-02

- `firmware/RTC_Test_IDF/`: a command is now one letter alone on a line
  (`C` + Enter); longer lines are ignored, and a partial line is dropped
  after 3 s of silence. Before, any `r`, `c`, `u`, `l` or `h` byte ran a
  command, so board output echoed back by the host tty while a monitor
  reopened the port could run an unrequested `U` (seen on 30/10/2026 after a
  USB hub reset). Tested on the reference board: `LH` ignored, `L` runs.
- `scripts/serial_log.py`: opens the port exclusively, and ends each command
  from the command file with a newline (`echo -n C` still works).

## 1.3.0 — 2026-10-30

- Results: a 68 h run against the NTP-disciplined PC clock, −76.42 ppm by
  least-squares over 11 hourly points (rms residual 24 ms), and 17.2 h on
  the backup cell alone at −76.6 ppm with no time lost
  ([results/RESULTS.md §7](results/RESULTS.md#7-long-run-against-the-pc-clock-m)).
- `scripts/plot_drift.py`: drift chart from `hourly.csv` in light and dark
  SVG, with the ±20 ppm crystal envelope and a least-squares fit, plus a
  1280×640 social card.
- README: badges, the drift chart, contents links, a known issue (echo on
  port reopen can run an unrequested `U`), and how to share a result.
- `CONTRIBUTING.md` and issue forms for bug reports and RTC measurements.

## 1.2.1 — 2026-10-29

- `scripts/serial_log.py`: on USB unplug, logs one read error and waits for
  the port to return instead of logging an error every second, and does not
  try to reset a board that is not there. Drops output the board buffered
  while the port was closed.
- `scripts/daily_summary.py`: new *USB drops* column. Lines replayed from the
  USB buffer at port open no longer count as RTC jumps, and the silence while
  the port is gone no longer counts as ESP32 stalls.
- README: descriptive title and use cases; the logger uses the
  `/dev/serial/by-id/` path.

## 1.2.0 — 2026-10-28

- Daily log: `scripts/serial_log.py` writes one log per day when given a
  directory, stamps each line with the full host date and time when its first
  byte arrives, resets the ESP32 through RTS if the console is silent for
  30 s, and with `--summary` refreshes the daily summary every hour.
- `scripts/daily_summary.py`: per-day table (`results/daily/DAILY.md`) and
  hourly RTC − PC points (`hourly.csv`), using the NTP-disciplined PC clock as
  reference. Also collects `C` results (`manual_checks.csv`).

## 1.1.0 — 2026-10-27

- `firmware/RTC_Test_IDF/`: RTC test for ESP-IDF v6.1. It prints the RTC
  time once per second and supports `U`, `C`, `R`, `L` and `H`. It uses a C
  DS1302 driver with the same bus timing as `ds1302.h`, a USB-Serial-JTAG
  console with a 50 ms write timeout, and `esp_netif_sntp` for NTP. WiFi runs
  only during `U` and `C`. The WiFi network and password come from
  `menuconfig` or a git-ignored `sdkconfig.defaults.local`.

## 1.0.0 — 2026-10-27

First release.

- Normal mode: offline RTC clock, printed once per second as Unix epoch and
  local time, with the time since the last network update.
- `U`: set the RTC from NTP, written so CE falls on the UTC second, then
  verified on the first tick. The RTC − UTC phase is stored in battery-backed
  RTC RAM.
- `C`: RTC − UTC at millisecond resolution, plus drift since the last `U` in ppm.
- `B`: non-destructive suite: register sanity, write protect, bus
  integrity, tick stability offline and under WiFi RF stress, and a 10-minute
  absolute accuracy test against NTP.
- `D`: destructive suite: oscillator start-up time and ten calendar rollover
  cases, with the RTC time restored to sub-millisecond afterwards.
- `T`, `E`, `S`, `R`, `L`, `W`: bus test, bus timing, status, register dump,
  last update, WiFi keep-alive.
- Own DS1302 driver (`ds1302.h`) with worst-case datasheet timing. It turns
  the IO line around with `gpio_set_direction()`, because `pinMode()` costs
  12.2 ms per call on ESP32-C5 LP-capable pins.
- Own SNTP client that reports the raw offset and round-trip delay.
