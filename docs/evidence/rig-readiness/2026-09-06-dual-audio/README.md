# Standard recording with both microphones

**Verified live on 2026-09-06:** normal preparation recorded and validated all **seven** streams together. The user explicitly requested this integration, superseding the earlier standalone-only boundary. Robot acoustic tuning remains an onsite acceptance task.

## Implementation

Normal start/health/preparation require both physical microphones. I2S uses its named ALSA card; RODE is resolved by USB `19f7:001c` and model rather than guessed card number. Missing, duplicate or busy microphones do not silently fall back to six streams.

Each full session retains `audio.wav` (I2S stereo PCM32, active channel 0) and adds `audio_usb.wav` (RODE mono PCM24), both at 48 kHz. Each has separate `_meta.json` and `_arecord.log`. Current gain is inspected/recorded and preserved. Audio processes are monitored and finalized together; failure causes recorder failure rather than a successful-looking session. RODE clipping is an explicit validation failure for preparation.

Host launch/stop bounds are saved separately. The microphones have independent clocks; sample alignment and drift compensation have not been measured or implemented.

## Live test

Both installed recorder copies matched the inspected local source hash `968faa9f54bcdb511cff01917c4161cabc8e238af473c190818ccb0357fc9ce8`. The standard installer backed up both to `/home/valle/Documents/cooking_arm/control/backups/install_20260906_171243_8567f142`, then installed SHA-256 `9d577bce26e515ab4e655c1ba2b21a83874060cba2b59f05756bc16d9b533959`. No packages, OS/boot settings, credentials or profiles were replaced.

Executed from Windows: `python -X utf8 -B scripts/ops/prepare_pi_recording.py`. This used the normal controller start path with 30 seconds and ten-second snapshots, validated on the Pi, verified actual CookingRig client identity/final idle state and opened the manual-start terminal.

Run: `rig_20260906_171305_1b8cbe4f`

Session: `/home/valle/Documents/cooking_arm/logs/session_20260906_171306`

| Stream | Result |
| --- | --- |
| BME680 | Pass; 27 samples |
| SCD4x | Pass; 5 samples |
| PMS5003 | Pass; 20 samples; zero particles valid |
| MLX90640 thermal | Pass; 27 frames, about 0.97 Hz (4 Hz configured remains an unmet throughput target) |
| Camera | Pass; 27 decoded JPEGs |
| Existing I2S mic | Pass; 27.625 s, stereo 48 kHz PCM32, no active-channel clipping |
| Additional RODE USB mic | Pass; 27.501 s, mono 48 kHz PCM24, peak -23.81 dBFS, zero clipped samples/long zero runs; gain +12 dB |

Initialization consumes part of the requested 30-second session, hence the shorter audio duration. Both mics appeared running with increasing WAV sizes in the same live snapshots. This establishes concurrent short capture, not calibrated timing alignment, endurance or cooking-sound separation.

Preparation returned `ready_for_manual_start`, validator exit 0 and seven pass statuses. The PowerShell marker confirmed the project cwd and PID 19400 at creation. No indefinite experiment was started and no raw sessions were downloaded. Both microphones finished; the rig was idle at handover. The unchanged manual-start command now covers all seven streams.

Evidence: [verification](verification.json), [complete stream validation](validation.json), [local checks](local_checks.json). Full preparation/network logs remain in ignored `output/rig_preparation/prepare_20260906_171300_b3a8d9/`; raw files remain on the Pi. [Documentation index](../../../README.md), [scenario commands](../../../descriptions/sensor_rig_restart_guide.md#command-reference-by-scenario).

## Remaining acceptance

Earlier home speech was human-approved as clear/loud at about 25 cm and +12 dB, with a brief clipped event retained in that evidence. This later background test does not erase the earlier clipping. At the robot, follow the guide's mounting/ventilation/cooking comparisons, choose gain/placement/DSP, listen/repeat and run all seven streams at the chosen settings. Full-cycle endurance, precise synchronization and reconnect persistence remain unverified.
