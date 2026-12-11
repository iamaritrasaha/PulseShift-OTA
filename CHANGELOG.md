# PulseShift Firmware Changelog

Notes below are reproduced verbatim from each release's signed `PulseShift-ota.json` manifest (the same text the Android app displays before installing an update).

## 2.9.0

- **Unified BLE Authentication Protocol v3.2**: Added per-device client credentials, challenge-response session authentication, counter-protected HMAC command envelopes, PIN throttling, owner recovery secret support, and authorized device management across the BLE GATT service.
- **OTA and Version Integrity**: Packed v3 OTA status payloads with active and pending rollback slot metadata, hardened OTA command authorization across v2 and v3 sessions, and added host security/protocol regression suites.
- **Version**: `PULSESHIFT_FW_VERSION` is now 2.9.0.

## 2.8.0

- **Four-tier Session 2 CAN telemetry**: Added passive in-RAM aggregation (`TelemetryAggregator`) for 2025 Bajaj Pulsar NS125 ABS Session 2 CAN signals with independent per-source timestamps, freshness timeouts (500 ms fast engine, 1,500 ms slow, 2,000 ms reserved, 750 ms liveness), and lock-free seqlock snapshots.
- **Verified RPM & shift-light isolation preserved**: `RpmCandidateMonitor` (`0x301.b0 * 40`, max 10,200 RPM) remains the single authoritative source for production RPM and shift-light thresholds; experimental Tier 2/3 candidates remain strictly classified as unverified and never drive production shift-light or safety logic.
- **New BLE telemetry characteristics**:
  - `fe12d219-3d4f-4b9d-a21c-92782ecb4000` (Fast Telemetry, 20 bytes LE, 40 Hz / 25 ms): verified RPM raw, battery/throttle/ignition/MAP/injector-related raw values, OEM cluster lamps, packed ECU state bits, `0x301`/`0x453`/`0x12B` message-activity mask, and per-source freshness flags.
  - `fe12d21a-3d4f-4b9d-a21c-92782ecb4000` (Slow Diagnostics, 20 bytes LE, 4 Hz / 250 ms): engine/intake temperatures, fuel rate, O2, fuel trim, IACV, EVAP, closed-loop status, and per-source freshness flags.
  - Advertises `BLE_FEAT_TIERED_TELEMETRY` (`1 << 27`) in Capabilities (`...d218`).
- **Backwards compatibility**: All existing BLE service/characteristic UUIDs (`...d211`–`...d218`), `BleRpmPacket` bytes 18–19 (`ExperimentalVoltageProbe`), configuration NVS, OTA, and diagnostic log workflows remain unchanged.
- **Version**: `PULSESHIFT_FW_VERSION` is now 2.8.0.

## 2.7.0

- **Standardized physical LED configurations**: The firmware accepts exactly 13 even-numbered strip configurations (6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30 LEDs). Odd counts, below-6 and above-30 values are rejected by `SET_LED_COUNT`, lighting-setup saves, full-configuration saves and `validateConfig`, including staged transactions, so a saved configuration cannot bypass validation.
- **Deterministic zone distribution**: The six logical RGB zones stay fixed; physical pixel `i` uses zone `floor(i × 6 / N)` for an N-LED strip. RPM progression stays proportional (first LED at the minimum threshold, last LED at the maximum for every supported count).
- **Backward compatibility**: Configuration blobs from older firmware with unsupported counts are normalized on load (≤6 → 6, ≥30 → 30, odd rounds down) instead of being discarded; colors, thresholds, animations and the rest of the record are preserved. Live BLE writes remain strict and are never normalized.
- **Protocol discovery**: Snapshot TLV 0x1F now reports the supported range (6..30) and a new optional TLV 0x23 lists the exact 13 supported counts. Older clients skip the new tag; the 0x1F shape is unchanged.
- **Version**: `PULSESHIFT_FW_VERSION` is now 2.7.0.

## 2.6.7

- **Automated distribution**: Firmware releases are now built, tested, signed and published automatically to the public PulseShift-OTA repository from the development repository. This commissioning release carries no firmware behavior changes: the application is functionally identical to v2.6.6.
- **Initial flashing package**: New customers can install PulseShift from scratch with `PulseShift-Initial-Flash.zip`, which contains the bootloader, partition table, initial OTA data and the PSOT-signed application at their exact flash offsets, plus one-command Windows and macOS/Linux flash scripts. No development tools or source code are required.
- **Verification unchanged**: Images keep the existing PSOT ECDSA P-256 authentication and the existing SHA-256 and CRC-32 checks. OTA updates through the Android app behave exactly as before.

## 2.6.6

- **CAN capture durability**: A power loss during a flash flush no longer marks the whole capture damaged. Torn captures are preserved with their aligned record prefix, stay exportable over BLE and serial `DUMP`, and boot as a preserved prior session instead of forcing a `CLEAR YES` erasure.
- **BLE capture export**: `GET_CAPTURE_PAGE` no longer refuses captures whose last flush was interrupted; the aligned prefix is exported and per-record CRC checks still guard every exported record.
- **Challenge binding (security)**: OTA/auth challenges are now bound to the requesting BLE connection. A proof from a different link is rejected without consuming the challenge or counting an auth failure, and malformed proofs are rejected with `INVALID_PARAM` without consuming anything, so an in-range client can no longer burn the owner's pending challenge.
- **Session handling**: Only the authorized connection can refresh its own session activity; a foreign connection can no longer extend another client's session.
- **Calibration integrity**: Calibration sessions are bound to the decoder geometry (CAN ID, extended flag, byte index, width, endianness); a decoder change mid-session aborts the session instead of committing mismatched points. The capture window is 2 s, commit rejects stale samples, and the computed-slope bound matches config validation.
- **Config decode safety**: The V5 lighting-setup decode no longer reads past the record (V5 records carry a 207-byte lighting setup, V6 213).
- **Live-path validation**: `SET_SHIFT_WARNING` rejects a warning threshold below the takeover RPM and `SET_CANDIDATE_SOURCE` rejects a byte window past the end of an 8-byte frame on the live path; staged paths remain validated at commit.
- **Diagnostics logger**: A short serial write no longer loses the retained tail or overflows the buffer on retry.
- **OTA**: A failed `endOta` now releases the handle through `esp_ota_abort` instead of leaking the OTA operations slot.
- **Storage recovery**: New `INIT STORAGE YES` console command reformats a corrupted LittleFS partition that fails to mount (erases the CAN capture and diagnostic logs); it is refused while the filesystem is mounted or during an OTA transfer, and `INIT STORAGE` on an unreadable filesystem now explains the options instead of dead-ending.
- Host tests extended: torn-capture lifecycle and export, challenge connection binding and proof-shape handling, and storage reformat recovery.

### Reliability audit fixes (shipped unreleased since 2.6.5)

- **Security (HIGH)**: v1 control page fetches (`GET_LOG_PAGE` `0x10`, `GET_CAPTURE_PAGE` `0x12`) now require an authenticated owner session bound to the requesting connection -- previously any BLE client in range could stream the raw CAN capture and diagnostic log. Cancel opcodes stay open; unauthenticated requests get an error chunk and a diagnostic event. Documented in `docs/BLE-PROTOCOL.md` §3.4.
- **Fixed**: BLE capture page export never started -- `bleExportBegin()` had no caller, so `GET_CAPTURE_PAGE` always answered with an empty end-of-capture page. The page request now activates the recorder's export cursor; the read handle is also held per page instead of per record.
- `SHIFT_LIGHTS_ENABLED` (RPM packet bit 3) now reports what the LED engine is actually rendering from live CAN data (verified bar, provisional preview or the warning overlay) instead of mirroring the calibration flag: the phone can no longer report shift lighting disabled while the preview drives the strip, nor enabled while a decorative effect renders.
- Serial `DUMP ALL` streams in bounded chunks from the main loop instead of blocking for minutes: a full-flash export can no longer trip the 5 s task watchdog and panic-reboot mid-export. `DUMP CANCEL` aborts mid-stream; long flash verify/truncate loops feed the watchdog.
- Bounded bus-off auto-recovery (1→16 s exponential backoff, 5 attempts): a transient bus-off no longer leaves the shift light dead until a manual power cycle. Listen-only re-entry is safe; the physical TX air-gap is untouched.
- Hardening: config/control command queues are flushed on disconnect (connection-handle reuse can no longer execute a departed client's commands), declared command payload lengths over 14 bytes are rejected with `INVALID_PARAM`, `staleTransitions` counts real signal dropouts, decoder changes no longer extend the freshness window without a new frame, and the queue-overflow comment now matches the drop-newest policy.
- Host tests extended: auth-gated page fetches, disconnect queue flush, payload-length rejection, RPM status-flag rendering semantics and the bus-off recovery schedule.

### Preview diagnostics and config synchronization fixes (shipped unreleased since 2.6.5)

- Fixed the provisional RPM preview's missing-CAN safeguard hiding the boot sweep and physical BOOT owner enrollment pulse. Only non-RPM indicators bypass the unverified candidate gate; live RPM bars still blank when stale/invalid.
- The Serial `RPM MULTIPLIER` command now updates the authoritative NVS-backed active config and synchronizes the same decoder used by BLE and LEDs. Use `CONFIG SAVE` to persist; the firmware reports save failure rather than falsely claiming success.
- `CONFIG RESET` now reports when NVS persistence fails, instead of claiming successful saving.
- Host regression tests cover preview boot, owner enrollment indicator, stale-data blanking and CAN fault priority.
- Explicit RPM bench testing also works offline when the selected lighting effect is the verified RPM bar; once the temporary test ends, an unavailable or unverified live signal returns the bar to blank. Hardware faults still take precedence.
- Added authenticated BLE v2 opcodes `SET_CAPTURE_STAGE` (`0x54`) and `SET_LED_TEST_RPM` (`0x55`, 10s timer) to support the planned Android terminal; existing clients remain compatible and capability flags advertise the additions. App-side implementation is still pending in its separate local project.

### Standalone provisional RPM preview (shipped unreleased since 2.6.5)

- Fresh configurations select effect 5, a live unverified RPM preview using the existing CAN 0x301 byte 0 and provisional multiplier 40.0. Estimated RPM now drives the full six-stage bar and configured warning without a phone or PC after flashing.
- Independent calibration is **not** asserted or bypassed. Verified effect 4 retains its bound-fingerprint requirements. Preview has no stationary-only/RPM software lock and is not a validated riding shift cue.
- Missing, stale or invalid candidate data blanks the preview and clears hysteresis latches; a CAN fault retains precedence. CAN remains physically and logically receive-only.
- Previously saved NVS effect choice is preserved during upgrade. Reset defaults or select effect 5 explicitly to activate on existing hardware. Bench and vehicle verification pending.
