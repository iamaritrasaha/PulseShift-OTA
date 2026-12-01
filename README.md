<p align="center">
  <img src="assets/pulseshift_logo_round.png" alt="PulseShift logo" width="140" height="140">
</p>

# PulseShift OTA

Official firmware releases for the **PulseShift smart shift-light controller**.

PulseShift uses an ESP32 controller and Bluetooth LE. The PulseShift Android app checks this
repository for updates, verifies them, and sends them to the controller.

> PulseShift is proprietary software. Copyright (c) 2026 Aritra Saha. All rights reserved.
> This repository contains compiled firmware, signed release data, wiring diagrams, and
> documentation only. It does not contain source code, build files, signing keys, or other
> development materials. Firmware may not be copied, modified, redistributed, or reused
> without prior written permission, except as permitted by law.

## Where to start

- [Install a brand-new controller](#first-time-installation)
- [Update an existing controller](#update-from-the-app)
- [Understand the hardware](#hardware-setup)
- [Verify downloaded files](#verify-a-downloaded-release)
- [Contribute as a developer or maintainer](#developer-and-maintainer-guide)

## System overview

```mermaid
flowchart LR
    REPO[PulseShift-OTA repository<br/>signed releases]
    APP[PulseShift Android app]
    ESP[ESP32 controller]
    CAN[Motorcycle CAN bus]
    LED[6 or supported WS2812B LEDs]

    REPO -->|1. Download manifest and firmware| APP
    APP -->|2. Verify, then transfer over BLE| ESP
    CAN -->|3. Receive CAN traffic| ESP
    ESP -->|4. Drive RPM data| LED
```

The firmware package is downloaded by the phone, checked, transferred to the controller,
checked again, and only then activated.

```mermaid
sequenceDiagram
    participant Repo as OTA repository
    participant App as Android app
    participant ESP as ESP32 controller

    Repo-->>App: Release manifest and signatures
    App->>App: Check version, layout, size and SHA-256
    App->>App: Verify ECDSA P-256 signatures
    Repo-->>App: Signed firmware package
    App->>ESP: Transfer package over Bluetooth LE
    ESP->>ESP: Verify package and PSOT trailer
    ESP->>ESP: Write inactive OTA application slot
    ESP->>ESP: Start new firmware
    alt Startup succeeds
        ESP-->>App: Update complete
    else Startup fails
        ESP-->>ESP: Restore the previous firmware slot
    end
```

## Quick start

Choose the situation that matches your controller:

| Your controller | What to do |
| --- | --- |
| Brand-new or blank ESP32 | [Install the firmware over USB](#first-time-installation) |
| Already running PulseShift 2.6.2 or newer | [Update through the Android app](#update-from-the-app) |
| Older than 2.6.2 | [Use the signed recovery package](#recover-an-older-controller) |

**Latest stable release:** [PulseShift v2.6.7](https://github.com/iamaritrasaha/PulseShift-OTA/releases/latest)

## Project team

PulseShift is developed by:

- **Aritra Saha** - software and overall project development
- **Pritam Debnath** - co-developer and hardware engineering lead
  ([Instagram: debnath_og](https://instagram.com/debnath_og))

## First-time installation

Use this only for a blank controller or a controller that has never been set up.

### What you need

- A PC or Mac
- Python 3
- A USB data cable
- The ESP32 controller

### Steps

1. Download
   [PulseShift-Initial-Flash.zip](https://github.com/iamaritrasaha/PulseShift-OTA/releases/latest/download/PulseShift-Initial-Flash.zip).

2. Install the flashing tool:

   ```sh
   pip install esptool
   ```

3. Extract the downloaded ZIP file.

4. Open a terminal or Command Prompt in the extracted folder.

5. Find the board's USB port:
   - **Windows:** open Device Manager and look for a COM port, for example `COM5`
   - **macOS/Linux:** use a port such as `/dev/cu.usbserial-*`, `/dev/ttyUSB0`,
     or `/dev/ttyACM0`

6. Run the matching command:

   **Windows**

   ```bat
   flash-windows.cmd COM5
   ```

   You can also double-click `flash-windows.cmd` when one board is connected.

   **macOS or Linux**

   ```sh
   ./flash.sh /dev/ttyUSB0
   ```

7. Wait for all four files to be written and for the ESP32 to reboot.

If the tool gets stuck at `Connecting...`, hold the ESP32 **BOOT** button, wait for the
connection to begin, and then release the button.

After the board restarts, open the PulseShift Android app and connect by Bluetooth.
Check **Settings** to confirm the firmware version.

### What the installer writes

| File | Flash position | Purpose |
| --- | ---: | --- |
| `bootloader.bin` | `0x1000` | ESP32 bootloader |
| `partitions.bin` | `0x8000` | Dual-OTA partition table |
| `boot_app0.bin` | `0xe000` | Selects the initial application slot |
| `firmware.signed.bin` | `0x10000` | Signed PulseShift firmware |

The ZIP's `flash-manifest.json` contains checksums for these files. The installer writes
only the four files listed above and does not erase owner credentials or stored captures.

## Update from the app

Use this method for a controller already running PulseShift 2.6.2 or newer.

1. Park the motorcycle with the engine off and the ignition on.
2. Use a stable 5V power supply for the controller.
3. Install or update the PulseShift Android app.
4. Open the app and connect to the controller.
5. Open **Settings**, then **Firmware update**.
6. Review the available version and release notes.
7. Start the update.
8. Keep the phone close to the controller and keep power connected until it finishes and
   the controller restarts.

No manual file download is normally required.

## Recover an older controller

Controllers running firmware older than 2.6.2 cannot receive every future online update
directly. Use the
[latest signed recovery package](https://github.com/iamaritrasaha/PulseShift-OTA/releases/latest)
for a one-time USB recovery.

Download `PulseShift-Initial-Flash.zip`, follow the
[first-time installation steps](#first-time-installation), and then use the Android app for
future updates.

## Hardware setup

The supported setup is:

- ESP32 DevKit V1 (DOIT), 4 MiB flash
- SN65HVD230 CAN transceiver
- Six WS2812B LEDs
- Automotive-rated 5V buck converter

![PulseShift complete wiring](assets/pulseshift-wiring.svg)

Before connecting power, follow the complete
[PulseShift Hardware Setup Guide](HARDWARE-SETUP.md).

### Important safety rules

1. Keep GPIO17 physically disconnected from the CAN transceiver.
2. Connect the transceiver CTX pin directly to 3V3. Do not add a resistor.
3. Never connect motorcycle 12V directly to the ESP32 or LEDs.
4. Use a fused, automotive-rated 5V buck converter.
5. Do not add a third 120-ohm CAN terminator.

## How updates are protected

Each update is checked multiple times before it is installed:

1. The Android app downloads the release manifest.
2. It verifies the manifest's signature.
3. It checks the firmware version, layout, size, and SHA-256 checksum.
4. It downloads and verifies the signed firmware package.
5. The controller verifies the package again.
6. The controller starts the new firmware and automatically rolls back if it fails.

An interrupted update is discarded. The controller continues using the previously working
firmware.

## Supported controller

| Setting | Supported value |
| --- | --- |
| Chip | ESP32 |
| Board | ESP32 DevKit V1 (DOIT) |
| Flash size | 4 MiB |
| Partition layout | `esp32-devkit-v1-4m-dual-1280k` |
| Application slots | Two slots of 1,280 KiB each |
| Delivery | Bluetooth LE through the Android app |

The app refuses a firmware release when the controller does not match the release's required
hardware layout.

## Verify a downloaded release

### Check file integrity

Run this in the release folder:

```sh
sha256sum --check SHA256SUMS.txt
```

On Windows, PowerShell can calculate and compare each checksum with this script:

```powershell
Get-FileHash .\PulseShift.signed.bin -Algorithm SHA256
Get-Content .\SHA256SUMS.txt
```

### Check signatures and authenticity

Python 3 and the `cryptography` package are required:

```sh
pip install cryptography
python tools/verify_release.py releases/vX.Y.Z
```

Replace `vX.Y.Z` with the release folder you downloaded, for example
`releases/v2.6.7`.

The verification script checks:

- Manifest and firmware signatures
- Package CRC-32
- Package size
- Firmware SHA-256 digest

The OTA trust anchor fingerprint is:

```text
0b43f147470e9d34a119c92733630784bd6affd862921e1b2f915f8db4fd3da7
```

A SHA-256 checksum confirms that a file was not damaged. The digital signatures prove that
a file was signed by PulseShift.

## Developer and maintainer guide

This repository is the public distribution repository. Firmware source code and private
signing keys are not stored here. A firmware version is normally built and signed in the
private development repository, then published here as release artifacts.

```mermaid
flowchart TD
    DEV[Private firmware development]
    TEST[Test firmware]
    SIGN[Sign with private OTA key]
    PACK[Create initial-flash ZIP]
    SUM[Generate SHA256SUMS.txt]
    PUB[Publish release folder]
    CI[GitHub verification workflow]
    APP[Android app receives stable release]

    DEV --> TEST
    TEST --> SIGN
    SIGN --> PACK
    PACK --> SUM
    SUM --> PUB
    PUB --> CI
    CI -->|Signature and checksum checks pass| APP
```

### Set up the repository locally

Install Git and Python 3. Then run:

```sh
git clone https://github.com/iamaritrasaha/PulseShift-OTA.git
cd PulseShift-OTA
python -m pip install --upgrade pip
python -m pip install cryptography
```

On Windows, use `py` instead of `python` if `python` is not recognized:

```bat
py -m pip install --upgrade pip
py -m pip install cryptography
```

### Verify local files

Verify every release:

```sh
python tools/verify_release.py .
```

Verify only one release:

```sh
python tools/verify_release.py releases/v2.6.7
```

The command returns an exit status of `0` only when every required check passes.

On Windows:

```bat
py tools\verify_release.py .
```

### Change documentation or assets

For README, hardware-guide, diagram, or documentation changes:

1. Create a branch:

   ```sh
   git switch -c docs/my-change
   ```

2. Edit the relevant Markdown or file in `assets/`.
3. Run `git diff --check` and review the diff.
4. Run the release verifier.
5. Commit and open a pull request.

Do not place firmware source, private keys, certificates, `.elf` files, or signing credentials
in this repository.

### What the automated check does

The GitHub Actions workflow [.github/workflows/verify.yml](.github/workflows/verify.yml)
runs on pushes and pull requests. It:

1. Installs Python 3.12 and `cryptography`.
2. Runs `python tools/verify_release.py .`.
3. Rejects source-code and private-key file types that must not be distributed publicly.
4. Requires all repository releases to pass the configured trust anchor, layout, size,
   SHA-256, CRC-32, manifest, and firmware signature checks.

For a pull request to pass, all verification steps must succeed before the branch can be
merged.

## Repository contents

```text
PulseShift-OTA/
├── README.md
├── CHANGELOG.md
├── HARDWARE-SETUP.md
├── assets/
├── releases/
│   └── vX.Y.Z/
│       ├── PulseShift.signed.bin
│       ├── PulseShift-ota.json
│       ├── PulseShift-ota.json.sig
│       ├── PulseShift-Initial-Flash.zip
│       └── SHA256SUMS.txt
└── tools/
    └── verify_release.py
```

The [Releases page](https://github.com/iamaritrasaha/PulseShift-OTA/releases) is the
authoritative source for firmware updates. The `releases/` folder contains the same public
release files for direct downloads and auditing.

Draft and pre-release versions are ignored by the Android app.

## Frequently asked questions

### Where is the firmware source code?

PulseShift is proprietary, so this repository does not publish source code or development
files.

### Can I analyze or decompile the firmware?

The binary is available to download and verify. It remains copyrighted and may not be
redistributed or reused. Signatures confirm the publisher and data integrity; they do not
grant permission to modify or republish the firmware.

### Why does the app say no update is available?

The app ignores draft and pre-release versions. A stable release is shown only if it is newer
than the firmware currently running on the controller.

### What happens if an update fails?

The controller keeps the previous working firmware. If the new firmware fails its startup
checks, the bootloader restores the previous application automatically.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for release history. Release notes come from the signed
release manifest and are also shown in the Android app.

## Legal

PulseShift, the PulseShift firmware, and the PulseShift Android app are proprietary
software. Copyright (c) 2026 Aritra Saha. All rights reserved.

No license is granted by this repository to copy, modify, redistribute, or reuse the firmware
or its metadata, except as permitted by law.
