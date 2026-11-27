<p align="center">
  <img src="assets/pulseshift_logo_round.png" alt="PulseShift Logo" width="140" height="140">
</p>

# PulseShift Firmware Updates

**Official public distribution of compiled, signed firmware updates for the PulseShift smart shift-light controller.**

Updates are delivered to the controller over Bluetooth LE by the PulseShift Android companion app. This repository is the update source the app checks for new stable firmware releases, and the home of the official [hardware setup guide](HARDWARE-SETUP.md).

> PulseShift is a proprietary product, Copyright (c) 2026 Aritra Saha. All rights reserved.
> This repository publishes **compiled release binaries and their signed metadata only**.
> It is not an open-source firmware repository: no source code, no build files, no development
> materials, and no signing keys are published here. Redistribution or reuse of the firmware
> is not permitted without prior written permission, except as permitted by law.

## At a glance

| | |
| --- | --- |
| Latest stable release | [v2.7.0](https://github.com/iamaritrasaha/PulseShift-OTA/releases/latest) |
| Release channel | Stable |
| Controller | ESP32 DevKit V1 (DOIT), 4 MiB flash |
| OTA layout | `esp32-devkit-v1-4m-dual-1280k`, dual 1,280 KiB application slots |
| Metadata schema | `PulseShift-ota.json` schema 1, signed with ECDSA P-256 |
| Package authentication | PSOT signature trailer: ECDSA P-256 over SHA-256, plus CRC-32 |
| Delivery | Bluetooth LE, driven by the PulseShift Android app |
| Update type | Application-only package, up to 1,280 KiB per slot |

## What this repository contains

```
PulseShift-OTA/
├── README.md
├── CHANGELOG.md
├── HARDWARE-SETUP.md                 Official installation guide with circuit diagrams
├── assets/                           Logo and wiring/circuit diagrams used by the guides
├── releases/
│   └── v<version>/
│       ├── PulseShift.signed.bin             Compiled application firmware with its signature trailer
│       ├── PulseShift-ota.json               Signed release metadata: version, layout, size, SHA-256, notes
│       ├── PulseShift-ota.json.sig           Detached signature over the manifest
│       ├── PulseShift-Initial-Flash.zip      First-time USB installation package (see below)
│       └── SHA256SUMS.txt                    SHA-256 checksums of the files above
└── tools/
    └── verify_release.py              Optional offline verification script (public material)
```

The **Releases** tab is the authoritative update channel. The Android app reads stable
`vX.Y.Z` releases and their assets. The copies under `releases/` are the same byte-for-byte
files, kept for direct download and auditing. Draft releases and pre-releases are ignored by
the app.

## How an update reaches your controller

1. The PulseShift Android app checks the latest stable release in this repository.
2. The app downloads `PulseShift-ota.json` and `PulseShift-ota.json.sig` and verifies the
   manifest signature against the PulseShift OTA trust anchor that is built into the app.
3. The app validates the manifest: firmware version, hardware layout, chip, slot size,
   package size and SHA-256 digest.
4. The app downloads `PulseShift.signed.bin`, checks its size and SHA-256 against the signed
   manifest, and verifies the package signature against the same trust anchor.
5. The verified package is transferred to the controller over Bluetooth LE. The controller
   independently re-verifies integrity and authenticity, installs the update into the inactive
   slot, and activates it only after a successful post-boot self-test.

Every stage must pass before anything is installed. A release that fails any check is
rejected, never installed.

## First-time installation (new controller)

A brand-new controller ships blank and cannot receive OTA updates yet; its first firmware is
installed over USB. Every stable release carries `PulseShift-Initial-Flash.zip`, which contains
everything required. No source code, no development tools and no account are needed.

Download it directly from the latest stable release:

```
https://github.com/iamaritrasaha/PulseShift-OTA/releases/latest/download/PulseShift-Initial-Flash.zip
```

The package installs four images at exact flash offsets:

| File | Offset | Role |
| --- | --- | --- |
| `bootloader.bin` | 0x1000 | ESP32 second-stage bootloader |
| `partitions.bin` | 0x8000 | Partition table (dual OTA layout) |
| `boot_app0.bin` | 0xe000 | Initial OTA data selecting the application slot |
| `firmware.signed.bin` | 0x10000 | The PSOT-signed PulseShift application, the same authenticated image the Android app installs on later updates |

Prerequisites: a computer with Python 3 ([python.org](https://www.python.org)), a USB data cable
and the controller connected by USB.

1. Install the flashing utility once: `pip install esptool`
2. Unzip the package and open the extracted folder.
3. Run the one-command script for your system:
   - Windows: `flash-windows.cmd COM5`, using your board's port from Device Manager
     (double-clicking `flash-windows.cmd` also works when a single board is connected)
   - macOS/Linux: `./flash.sh /dev/ttyUSB0` (or `/dev/ttyACM0`)
4. Wait while the tool writes and verifies all four images. The controller reboots by itself
   when done. If the tool stalls at Connecting..., hold the BOOT button on the board while it
   connects, then release.
5. Open the PulseShift Android app, connect over Bluetooth and check **Settings** to confirm
   the reported firmware version.

`flash-manifest.json` inside the package lists the SHA-256 of every image, and the ZIP itself is
covered by the release's `SHA256SUMS.txt`. The scripts write only the four images above: stored
captures and owner credentials on an already-configured controller are preserved. From the first
installation on, every future update arrives through the app as described in the next section.

## Updating your controller

1. Install or update the PulseShift Android app from Google Play.
2. Power the controller from a stable external supply. Park the motorcycle with the engine
   off and the ignition on.
3. Open the app, connect to the controller and open **Settings**, then **Firmware update**.
4. The app shows the latest available release with its version and release notes. Review the
   notes, then start the update.
5. Keep the phone near the controller and keep power stable until the update completes and
   the controller reboots. The app reports progress throughout the transfer.

No manual download is needed for a normal update. Manual verification of a downloaded file
is described below and is always optional.

## Hardware setup

The PulseShift controller is a DOIT ESP32 DevKit V1 with an SN65HVD230 CAN transceiver
(wired permanently listen-only), a 6-LED WS2812B shift-light strip and a regulated 5V
automotive power supply.

![PulseShift complete wiring](assets/pulseshift-wiring.svg)

Three safety rules matter most when assembling or servicing the hardware:

1. GPIO17 must remain physically disconnected from the transceiver (air gap).
2. The transceiver CTX pin must be clamped directly to the 3.3V rail (no resistor).
3. Motorcycle 12V must never feed the ESP32 or the LEDs directly; power comes from a fused,
   automotive-rated 5V buck converter.

The full guide, with every circuit diagram, the pin mapping table, termination checks,
power conditioning and a pre-power-on checklist, is in [HARDWARE-SETUP.md](HARDWARE-SETUP.md).

## Update prerequisites and safety behavior

| Condition | Requirement |
| --- | --- |
| Controller firmware for online updates | 2.6.2 or newer. Older controllers are upgraded once through the manual signed-file recovery path. |
| Vehicle state | Parked, engine off, ignition on |
| CAN bus | Healthy, passive frames present, no active capture recording |
| Power | Stable bench supply or regulated wired controller power |
| Update scope | Application partitions only. ROM boot, bootloader, NVS, LittleFS and CAN transmit isolation are preserved. |

If new firmware fails its post-boot self-test, the bootloader rolls back to the previous
application slot automatically. An interrupted transfer is discarded; the previously
installed firmware keeps running.

## Hardware compatibility

Every signed manifest declares the hardware it supports, and the app refuses a release that
does not match the verified layout:

| Field | Value |
| --- | --- |
| `chip` | esp32 |
| `layout` | esp32-devkit-v1-4m-dual-1280k |
| Flash | 4 MiB |
| Application slots | Two, 1,280 KiB each (dual OTA) |

## Verify a download yourself

Checksums (integrity):

```sh
sha256sum --check SHA256SUMS.txt
```

Full verification (authenticity, optional, needs Python 3 with the `cryptography` package):

```sh
python tools/verify_release.py releases/vX.Y.Z
```

The script checks the manifest signature, the firmware package signature, CRC-32, sizes and
SHA-256 digests against the PulseShift OTA trust anchor.

Trust anchor: NIST P-256 public key, uncompressed SEC1 point, SHA-256 fingerprint:

```
0b43f147470e9d34a119c92733630784bd6affd862921e1b2f915f8db4fd3da7
```

A SHA-256 checksum proves that a file is uncorrupted. It does not prove who published it.
Authenticity comes from the ECDSA signatures, which the app and the controller verify
automatically on every update.

## Release channels

Only stable releases are published here today. The app ignores drafts and pre-releases, so
installing apps keep working unchanged when a beta channel is introduced later.

## Frequently asked questions

**Why is there no source code here?**
PulseShift is a proprietary product. This repository exists only to distribute compiled,
signed firmware updates to customers.

**Can I inspect the firmware binaries?**
You can download and inspect them. Compiled binaries remain the copyrighted property of the
author, and like any compiled binary they can be analyzed by determined parties. The
signatures guarantee that an update was approved by the publisher and has not been modified,
not that it is free to reuse.

**Can I publish a modified firmware or re-sign an update?**
No. Only releases signed with the publisher's key are accepted by the app and the controller.

**The app says there is no update.**
Drafts and pre-releases are invisible to the app by design. A release appears only when a
stable version newer than the installed firmware is published here.

**The update failed halfway. What happens to my controller?**
The controller keeps running the previously installed firmware. Partial transfers are
discarded and can be retried safely.

## Changelog

See [CHANGELOG.md](CHANGELOG.md). Release notes are reproduced verbatim from each release's
signed manifest, the same text the app displays before an update.

## Legal

PulseShift, the PulseShift firmware and the PulseShift Android app are proprietary software,
Copyright (c) 2026 Aritra Saha. All rights reserved. No license is granted by this
repository to copy, modify, redistribute or reuse the firmware or its metadata, except as
permitted by law.
