# PulseShift Hardware Setup

Official installation guide for the PulseShift controller: how the ESP32, the CAN
transceiver, the shift-light strip and the power supply connect together.

> PulseShift is a proprietary product, Copyright (c) 2026 Aritra Saha. All rights reserved.
> This guide documents how to install and connect the supported hardware. The firmware that
> runs on the controller is distributed only as compiled, signed updates through this
> repository. Schematics may be reproduced for installing and servicing a PulseShift
> controller, but not for making or redistributing derivative products.

## 1. System overview

The core system comprises four hardware elements:

| Element | Part | Role |
| --- | --- | --- |
| Microcontroller | DOIT ESP32 DevKit V1 (ESP-WROOM-32) | Runs the PulseShift firmware, receives signed OTA updates over BLE |
| CAN transceiver | SN65HVD230 3.3V transceiver | Reconstructs vehicle CAN traffic for the controller, physically prevented from transmitting |
| Shift light display | 6 addressable WS2812B RGB LEDs | Renders boot sweep, RPM stages, warning and commissioning states |
| Power supply | Automotive-rated regulated 5V DC-DC buck converter | Converts switched ignition 12V to a clean 5.0V rail |

![Hardware overview](assets/hardware-overview.svg)

## 2. Complete system wiring

![PulseShift complete wiring](assets/pulseshift-wiring.svg)

## 3. ESP32 DevKit V1 pinout

![ESP32 pinout](assets/esp32-pinout.svg)

### Pin mapping

| ESP32 Pin | Function | Connection Destination | Electrical Rule / Safety Constraint |
|---|---|---|---|
| **GPIO16 (RX2)** | TWAI RX | Transceiver CRX (Pin 4) | 3.3V digital input receiving reconstructed CAN bits. |
| **GPIO17 (TX2)** | TWAI TX | Physically Disconnected | Mandatory physical air gap; do not connect to transceiver CTX. |
| **3V3 Rail** | 3.3V Logic | Transceiver VCC (Pin 3) & CTX (Pin 1) | Powers transceiver; directly clamps CTX recessive (no resistor). |
| **GPIO27 (D27)** | LED Data | WS2812B DIN (First LED) | 3.3V NRZ via 330-470 ohm series resistor; optional 74AHCT125 buffer. |
| **VIN** | 5V Power | Regulated 5V Buck Output | Automotive-rated 5.0V input (max 5.5V); never connect 12V directly. |
| **GND** | Ground | Common System Ground | Common ground bonding ESP32, transceiver, LEDs, and power supply. |

![Main wiring](assets/main-wiring.svg)

## 4. Passive CAN circuit (SN65HVD230)

![SN65HVD230 circuit](assets/sn65hvd230-circuit.svg)

### Connection requirements

| SN65HVD230 Breakout Pin | Chip Function | Connection Destination | Purpose & Safety Rule |
|---|---|---|---|
| Pin 1 / CTX | D / TXD | ESP32 3V3 rail (direct wire) | **Forced recessive.** Directly tied to 3.3V (NO resistor) so the driver cannot transmit dominant bits. |
| Pin 2 / GND | GND | Common GND | Logic ground and reference for differential signals. |
| Pin 3 / 3V3 | VCC | ESP32 3V3 pin | Powered strictly from regulated 3.3V. **Never connect to 5V or 12V.** |
| Pin 4 / CRX | R / RXD | ESP32 GPIO16 | Drives 3.3V digital logic (reconstructed CAN bits) into ESP32 TWAI RX. |
| Pin 5 / Vref | Vref | Not connected | Nominal VCC/2 reference output. Leave open. |
| Pin 6 / CANL | CANL | Motorcycle CAN-L | Low-voltage differential bus line. |
| Pin 7 / CANH | CANH | Motorcycle CAN-H | High-voltage differential bus line. |
| Pin 8 / Rs | Rs | ESP32 GND (ground) | **Normal high-speed receiver mode.** Enables full 1 Mbps bandwidth. |

### Why Rs connects to GND

The SN65HVD230 datasheet defines Pin 8 (Rs) modes:

- **Rs to GND** (below 0.33 x VCC): normal high-speed mode, supporting data rates up to 1 Mbps.
  Many breakout boards hardwire Rs to GND on the PCB.
- **Rs through 10k to 100k ohm to GND**: slope control mode, limits slew rate to reduce EMI.
- **Rs to VCC** (above 0.75 x VCC): low-power standby, unsuitable for 500 kbps vehicle networks.

Connecting Rs to GND selects high-speed receiver operation. It does not enable transmission
by itself. Passive listen-only behavior is achieved through three independent safeguards:

1. **Physical air gap on GPIO17**: ESP32 GPIO17 stays physically disconnected from the
   transceiver CTX pin. The microcontroller cannot detect whether an external wire exists,
   so a physical inspection is mandatory.
2. **Forced recessive bias**: transceiver CTX (Pin 1) connects directly to the 3.3V rail
   (no resistor). A constant HIGH input clamps the differential driver permanently recessive.
3. **Listen-only controller mode**: the TWAI peripheral runs in listen-only mode, suppressing
   ACK and error frames in hardware.

### 120 ohm termination: do not add a third terminator

A standard CAN bus is terminated at both physical ends with 120 ohm resistors (60 ohms
nominal). PulseShift connects as a stub tap to an already terminated motorcycle network,
so the tap must not add another terminator: three 120 ohm resistors in parallel would drop
the bus to 40 ohms, increase transceiver current draw and can trigger ECU bus errors.

Check the breakout module before installation:

1. Unpower the module and disconnect all wiring.
2. Measure resistance across CANH and CANL with a multimeter.
3. If it measures about 120 ohms, locate the onboard SMD termination resistor (often labeled
   R2 or 1200) and desolder it, or cut the trace jumper.
4. If it measures open circuit, the board has no terminator and needs no change.

## 5. WS2812B shift-light circuit

![WS2812B circuit](assets/ws2812b-circuit.svg)

### Data line rules

- Install a **330 to 470 ohm series resistor** as close as possible to the first LED's DIN
  pin. It damps reflections, limits inrush current into the input protection diodes and
  prevents ringing.
- The first LED's DIN is a 3.3V-logic-driven input. The WS2812B datasheet specifies
  `Vih(min) = 0.7 x VDD = 3.5V` at 5.0V, so a 3.3V drive is out of formal specification.
  The supported build uses a direct drive that works reliably with short data leads; if your
  strip misbehaves, add an **SN74AHCT125** level shifter powered at 5V:
  pin 1 (OE) grounded, pin 2 (1A) to GPIO27 with an optional 10k pull-down, pin 3 (1Y) to
  the 330 ohm resistor into DIN, pin 14 (VCC) decoupled to pin 7 (GND) with a 100nF ceramic
  capacitor, unused inputs tied to 5V or GND.

### Power and polarity rules

- Install a **1000 uF / 10V (or 16V) electrolytic capacitor** directly across the strip's
  +5V and GND terminals to prevent voltage dips when all LEDs switch on at once.
- Observe capacitor polarity: the (+) lead goes to +5V, the striped (-) lead to GND.
- Keep the LED data lead short.

### LED direction

![LED direction](assets/led-direction.svg)

The strip is addressed from the end wired to GPIO27; the arrows in the diagram show the
rendering direction used by the boot sweep and RPM bar.

## 6. Power architecture and automotive protection

![Power safety](assets/power-safety.svg)

### Motorcycle power conditioning

1. **Inline fuse**: a 1A fast-blow fuse immediately downstream of the switched ignition
   +12V feed.
2. **DC-DC buck converter**: an automotive-rated, high-efficiency step-down converter from
   +12V to a stable 5.0V, minimum 2A capacity.
3. **Common ground**: chassis/battery ground, converter ground, ESP32 GND, LED GND and
   transceiver GND must all be bonded to a single common ground.

Never connect motorcycle 12V directly to ESP32 VIN, 3V3 or the LED strip. The input limit
at VIN is 5.5V.

### Bench and PC USB safety

- The ESP32 and the SN65HVD230 are powered safely by the PC USB 5.0V bus during bench work.
- The 6-LED strip draws up to about 360 mA at full brightness and is powered by the vehicle
  5V buck converter, not by the PC.
- **Do not bridge the buck converter output to ESP32 VIN while USB is connected.** Backfeeding
  the PC USB port can trigger overcurrent protection or damage the USB-to-UART converter.
  Only ground lines are shared between USB and vehicle wiring.

### Optional transient protection

- **CAN bus TVS diodes**: a bidirectional TVS array (such as PESD1CAN or AQ24CAN) between
  CANH to GND and CANL to GND suppresses ESD and inductive spikes.
- **Power rail TVS**: a unidirectional 18V TVS diode (such as SMBJ15A) across the converter's
  12V input protects against vehicle voltage surges.

## 7. Expected behavior

![Expected behavior](assets/expected-behavior.svg)

On a correct installation: the boot sweep plays on power-up, the RPM bar follows live CAN
traffic once a candidate signal is verified, and faults or stale data blank the bar instead
of showing wrong indications.

## 8. Pre-power-on checklist

1. Measure the buck converter output with a multimeter: strictly 5.0V (plus or minus 0.2V)
   before connecting the ESP32 or LEDs.
2. Confirm GPIO17 has no physical connection to the transceiver.
3. Confirm CTX is wired directly to 3V3 (no resistor).
4. Confirm Rs is at GND (or hardwired on the module).
5. Confirm no third 120 ohm terminator remains on the module (measure CANH to CANL).
6. Confirm the 1000 uF capacitor polarity across the strip power terminals.
7. Verify 0.0 ohms between ESP32 GND, converter negative, LED GND, transceiver GND and
   vehicle signal ground.

## 9. Critical safety rules

1. **Air-gap GPIO17**: it must remain physically disconnected from the transceiver at all
   times to prevent accidental transmissions.
2. **Clamp CTX to 3V3**: it must be wired directly to the 3.3V rail (no resistor) to force
   the recessive bus state.
3. **Regulate 12V power**: never connect motorcycle 12V directly to ESP32 VIN, 3V3 or the
   LED strips. Use a fused, automotive-rated 5V buck converter.

## 10. Updating the controller

Once assembled, firmware updates are delivered over Bluetooth LE by the PulseShift Android
app. See the [README](README.md) for the update flow, prerequisites and verification steps.

A controller that has never been flashed needs the one-time USB installation first: download
`PulseShift-Initial-Flash.zip` from the latest stable release and run the included one-command
flash script (esptool). The exact steps, flash offsets and prerequisites are in the
[First-time installation](README.md#first-time-installation-new-controller) section of the
[README](README.md). After that first installation, all updates arrive through the app.
