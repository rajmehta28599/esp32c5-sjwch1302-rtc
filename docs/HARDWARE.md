# Hardware

## Board under test

| Item | Part |
|---|---|
| MCU | ESP32-C5 (WROOM-1 module, 16 MB flash) |
| RTC | SJWCH1302Q-W, SOP8, marketed as a pin-for-pin DS1302 replacement |
| Crystal | SJK-7L32768KDY2400A8: 32.768 kHz, 3215 package, ±20 ppm, CL 12.5 pF, ESR ≤ 70 kΩ |
| Backup | cell on VCC1 (trickle charger left disabled) |

### Wiring

| RTC pin | Signal | ESP32-C5 |
|---|---|---|
| 1 | VCC2 (main supply) | 3.3 V |
| 2, 3 | X1, X2 | crystal |
| 4 | GND | GND |
| 5 | CE | GPIO0 |
| 6 | I/O | GPIO4 |
| 7 | SCLK | GPIO5 |
| 8 | VCC1 (backup) | cell |

```mermaid
flowchart LR
  subgraph MCU["ESP32-C5 WROOM-1"]
    G0["GPIO0"]
    G4["GPIO4"]
    G5["GPIO5"]
    V33["3.3 V"]
    GM["GND"]
  end
  subgraph RTC["SJWCH1302Q-W, SOP8"]
    CE["5 CE"]
    IO["6 I/O"]
    SCLK["7 SCLK"]
    VCC2["1 VCC2"]
    VCC1["8 VCC1"]
    X["2 X1, 3 X2"]
    GR["4 GND"]
  end
  XTAL["32.768 kHz crystal
  SJK-7L32768KDY2400A8
  CL 12.5 pF, ±20 ppm"]
  CELL["backup cell
  trickle charger off"]
  G0 -- "chip enable" --> CE
  G4 <-- "data, both ways" --> IO
  G5 -- "clock" --> SCLK
  V33 --> VCC2
  CELL --> VCC1
  X --- XTAL
  GM --- GR
```

GPIO0..6 are LP-capable pins on the ESP32-C5. That matters for the driver
(see [DEVELOPER.md](DEVELOPER.md#own-ds1302-driver-instead-of-a-library)).

## Crystal data (datasheet)

| Parameter | Value |
|---|---|
| Nominal frequency | 32.768 kHz |
| Frequency tolerance at 25 °C | ±20 ppm |
| Load capacitance CL | 12.5 pF |
| ESR | 70 kΩ max |
| Shunt capacitance C0 | 1.2 pF typ |
| Motional capacitance C1 | 3.7 fF typ |
| Turnover temperature | 25 ± 5 °C |
| Temperature coefficient | −0.04 ppm/°C² max |
| Drive level | 1 µW typ |
| Aging, first year | ±3 ppm max |

## DS1302Z+ vs SJWCH1302Q-W

DS1302Z+ values are quoted from the Maxim/Analog Devices *DS1302
Trickle-Charge Timekeeping Chip* datasheet, REV 3/15. No datasheet for the
SJWCH1302Q-W could be found. Its column holds only the supplier listing and
what was **measured** on this board.

| Parameter | DS1302Z+ (datasheet) | SJWCH1302Q-W |
|---|---|---|
| Package | 8-pin SO, 150 mil | SOP8 (supplier listing) |
| Operating temperature | 0 to +70 °C (DS1302ZN+: −40 to +85 °C) | 0 to 70 °C (supplier listing) |
| Pinout | VCC2, X1, X2, GND, CE, I/O, SCLK, VCC1 | drop-in on this PCB (measured: works) |
| Supply VCC1 / VCC2 | 2.0 to 5.5 V | not published; this board is designed to the DS1302Z+ range (2.0 to 5.5 V). Tested at 3.3 V only |
| Supply switchover | VCC2 when VCC2 > VCC1 + 0.2 V | not published |
| Timekeeping current on backup (VCC1) | 0.3 µA max at 2.0 V, 1 µA max at 5 V | not published, not measured. **Measured**: keeps time on the backup cell alone (17.2 h unplugged, same rate, CH = 0 after) |
| Timekeeping current on VCC2 | 25.3 µA max at 2.0 V, 81 µA max at 5 V | not published, not measured |
| Crystal load the oscillator is designed for | 6 pF | not published; measured behaviour suggests a much larger load (see below) |
| Crystal ESR | 45 kΩ max | not published; starts reliably with a 70 kΩ-max crystal |
| Oscillator start-up | "usually less than one second" | **measured** 102.6 to 115.0 ms (5 runs, avg 108.4 ms) |
| Clock halt (CH bit) | stops the oscillator | **measured**: stops it |
| Countdown chain reset on seconds write | yes | **measured**: yes (time restore error +29 µs) |
| Interface | 3-wire, SCLK ≤ 0.5 MHz at 2 V, ≤ 2 MHz at 5 V | **measured**: works with DS1302 protocol and 2.0 V worst-case timing |
| Clock/calendar registers | sec … year, WP, trickle charger | **measured**: same map, all fields valid BCD |
| 12/24 h mode | both | **measured**: both (12 h AM→PM and PM→AM pass) |
| Leap years | valid up to 2100 | **measured**: 2027 non-leap and 2028 leap pass |
| Year register | 00–99 | **measured**: 99 → 00 wrap |
| Write protect | WP bit blocks writes | **measured**: works |
| Trickle charger register power-on value | 0x5C (disabled) | **measured**: 0x5C |
| Battery-backed RAM | **31 bytes** | **measured: 30 usable.** Writes to RAM 8 are ignored and RAM 8 reads back RAM 7. |
| Burst mode (clock and RAM) | yes | **measured**: works, except RAM byte 8 |
| Accuracy | crystal + load match + temperature | **measured with this crystal: −78.0 ± 1.1 ppm** (−6.74 s/day, over 27 h); **−77.37 ppm (−6.685 s/day, least-squares) over 982.75 h (41 days)**, −274.15 s against the NTP-disciplined PC clock |

### What the RAM result means
Firmware written for a DS1302 that stores data in RTC RAM byte 8 will silently
read back byte 7 instead. Avoid byte 8. This firmware keeps its records in
bytes 0..4 and 10..14.

### What the accuracy result means over 41 days
Error after 982.75 h (40.95 days) without a time sync, at room temperature.
No DS1302Z+ was measured: its columns are **calculated** from the crystal
tolerance and the load analysis below. Only the SJWCH1302Q-W column is
measured ([results/RESULTS.md §9](../results/RESULTS.md#9-41-days-on-one-u-m)).

| | DS1302Z+, crystal matched to 6 pF (±20 ppm) | DS1302Z+ with this board's 12.5 pF crystal | SJWCH1302Q-W, this board |
|---|---|---|---|
| Rate | 0 ± 20 ppm (C) | +66 to +122 ppm, fast (C) | **−77.49 ppm since `U`, −77.37 ppm fit; slow (M)** |
| Per day | within ±1.7 s | +5.7 to +10.5 s | **−6.70 s** |
| After 40.95 days | within ±71 s | +234 to +432 s | **−274.15 s (M)** |
| Per 30 days | within ±52 s | +2.9 to +5.3 min | **−3.35 min** |
| Per year | within ±10.5 min | +35 to +64 min | **−41 min** |

Every millisecond-resolution run, from 27 h to 41 days, gave −76.4 to
−78.0 ppm. A firmware correction taken from the first 27 h (+78.0 ppm) would
have left +1.80 s after 41 days (C from M, §9 of the results), so a fixed
correction removes almost all of it at room temperature.

### Verdict

- **Function: a DS1302 drop-in, with one exception.** Register map, write
  protect, burst mode, 12/24 h, leap years, the 99 → 00 rollover, CH bit,
  countdown reset and the trickle-charger default all behave as the DS1302Z+
  datasheet describes (measured). Battery-backed RAM is **30 bytes, not 31**: byte 8 mirrors
  byte 7 (measured).
- **Accuracy: not a drop-in.** With the 12.5 pF crystal on this board the
  SJWCH1302Q-W runs **77.4 ppm slow**, 3.9 × the crystal's ±20 ppm, and the
  rate held from 27 h to 41 days, on USB power and on the backup cell
  (measured). A DS1302Z+ with the same crystal would also miss ±20 ppm, but
  **fast**, by +66 to +122 ppm (calculated), because the DS1302 is designed
  for a 6 pF crystal. The opposite sign shows the SJWCH1302Q-W loads the
  crystal far more than a DS1302: about 31 pF effective (calculated).
- **Specifications: not published** for the SJWCH1302Q-W (supply range,
  backup current, crystal load, ESR). The DS1302Z+ has a full datasheet.
- **For a design using it:** do not use RAM byte 8, and either correct the
  rate in firmware (one constant, measured per board design) or choose the
  crystal or load for this chip, then remeasure. A DS1302Z+ needs a 6 pF
  crystal, not the 12.5 pF part on this board.

## Why the clock runs slow: load capacitance (calculated)

A crystal oscillates at its marked frequency only when the circuit presents
exactly its rated load CL. The frequency shift for a different effective load CLx is

```
Δf/f ≈ (C1 / 2) · ( 1/(C0 + CLx) − 1/(C0 + CL) )      C1 = 3.7 fF, C0 = 1.2 pF, CL = 12.5 pF
```

| Effective load CLx | Predicted rate |
|---|---|
| 6 pF (DS1302 design value) | +122 ppm (fast) |
| 8 pF (6 pF + PCB stray) | +66 ppm (fast) |
| 12.5 pF (matched) | 0 ppm |
| 23 pF | −58 ppm |
| 31 pF | −78 ppm |
| 49 pF | −98 ppm |

![Crystal rate against effective load capacitance: the DS1302 design load of 6 pF gives +122 ppm, the rated 12.5 pF gives 0 ppm, and the measured −77.4 ppm needs about 31 pF](images/load-capacitance-light.svg#gh-light-mode-only)
![Crystal rate against effective load capacitance: the DS1302 design load of 6 pF gives +122 ppm, the rated 12.5 pF gives 0 ppm, and the measured −77.4 ppm needs about 31 pF](images/load-capacitance-dark.svg#gh-dark-mode-only)

*Calculated from the crystal datasheet (C0, C1, CL); the dashed line is the
measured 41-day rate. `scripts/plot_load.py`.*

The measured −77.4 ppm (41-day fit) means an effective load of **≈ 31 pF**
if the crystal is exactly on frequency. The crystal's ±20 ppm tolerance
widens that to **23–48 pF**. Either way, the oscillator loads the crystal with **2 to 4 times**
its rated 12.5 pF.

A genuine DS1302 with this 12.5 pF crystal would run **fast** (+66 to +122
ppm), so the SJWCH1302's oscillator is not behaving like the DS1302's. The DS1302
datasheet also says external noise makes the clock run *fast*. A clock that runs
*slow* points at too much capacitance, not at noise. Possible sources, to check
in this order:

1. capacitors fitted from X1/X2 to ground (the DS1302 needs none)
2. larger internal load capacitance in the SJWCH1302 than in the DS1302
3. flux residue or moisture around X1/X2 (clean with IPA; no ultrasonic
   cleaning, which the crystal datasheet warns against)
4. long X1/X2 traces or a ground pour close to them

The rate is stable: −75 ppm (first 63 h), −77.4 ppm (25 h, ±1 s
readout), −78.0 ± 1.1 ppm (27 h, millisecond readout), −76.4 ppm (68 h,
hourly fit), −76.8 ppm (7 days), −77.2 ppm (17 days since one `U`) and
−77.4 ppm (41 days, least-squares). That points to a
fixed load error, not a marginal oscillator. Start-up is fast (≈ 110 ms), which
also argues against a weak oscillator.

## Temperature (calculated, not measured)

Tuning-fork crystals lose frequency on both sides of the turnover temperature:
`Δf/f = −0.04 ppm/°C² × (T − T0)²` with T0 = 25 ± 5 °C. The table adds that to
the measured room-temperature bias of −78 ppm.

| Temperature | Crystal alone (T0 = 25 / worst T0) | Total with −78 ppm bias | Per day |
|---|---|---|---|
| 0 °C | −25 / −36 ppm | −103 / −114 ppm | −8.9 / −9.8 s |
| 25 °C | 0 / −1 ppm | −78 / −79 ppm | −6.7 / −6.8 s |
| 40 °C | −9 / −16 ppm | −87 / −94 ppm | −7.5 / −8.1 s |
| 70 °C | −81 / −100 ppm | −159 / −178 ppm | −13.7 / −15.4 s |

Aging adds up to ±3 ppm in the first year.

## Recommendations

1. **Find the excess load.** Inspect X1/X2 for fitted capacitors and remove
   them. Then rerun `B`, or `U` followed by `C` after 24 h. A matched load
   should land within ±20 ppm.
2. If the load cannot be fixed, the bias is stable enough to **correct in
   firmware**: `t_corrected = t_rtc + (t_rtc − t_last_sync) × 77.4e−6`
   (41-day fit; a 78e−6 constant from the first 27 h left +1.8 s after 41
   days). That leaves the temperature term (calculated up to −36 ppm at 0 °C, −16 ppm
   at 40 °C) and aging.
3. **Do not use RTC RAM byte 8.**
4. Measure the backup current and the low-voltage limit (procedures in
   [BENCHMARK.md](BENCHMARK.md#worst-case-conditions-that-need-extra-equipment))
   before relying on the published DS1302 battery-life figures. They are not
   published for this part.
