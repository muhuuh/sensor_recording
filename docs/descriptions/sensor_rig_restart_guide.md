# Sensor rig: the one guide to take with you

Updated **2026-09-06**. **Use this file for the coming days.** It contains the complete laptop/Pi setup and recording workflow, followed by optional explanations, recovery, wiring and a copyable Codex prompt. The former SSH/Tailscale guide has been merged here.

**Project home:** `C:\Users\valen\Documents\Code\sensor_recording`. Use this Codex project and the laptop commands below. The Pi remains named `cooking-pi` and keeps its existing `/home/valle/Documents/cooking_arm` installation; those names are intentional and do not need rebuilding.

**Preferred startup:** power the assembled Pi, connect this laptop to internet, then tell Codex **"Prepare the Pi for recording"** (or **`$prepare-pi-recording`**). Codex handles steps 1-3 automatically: enable the saved CookingRig hotspot, verify the actual Pi connection, run a 30-second test with 10-second value snapshots, check all seven saved streams on the Pi, and open a visible PowerShell in this project. Raw recordings stay on the Pi. It stops at the ready prompt: **you start the actual experiment using step 4**.

If preparation reports a failure, Codex diagnoses it before handing over. Human checks of wiring, camera framing/sound and robot movement still matter. The installed skill is Codex's procedure, not another human guide; this file remains the single operator reference.

**Daily order:** human power/internet -> Codex preparation -> your manual start in step 4 -> stop/save -> optional transfer -> shutdown. Steps 1-3 below document the same preparation process for reference or manual fallback; do not run another test after Codex has already completed it.

**All command blocks are entered in Windows PowerShell on this laptop.** The helper runs the Pi commands over SSH and keeps recording alive in tmux; you do not open a Pi terminal or manage tmux yourself. **HUMAN** means a physical/UI step. **WINDOWS / CODEX** means a command you or Codex can run from the laptop.

**Recording saves on the Pi. Transferring files is optional.** Closing the live viewer does not stop a recording. A positive duration stops and saves automatically; duration `0` waits for your stop command.

## Command reference by scenario

This is the single place for maintained operating commands as scenarios are added. [docs/README.md](../README.md) is the documentation index. Earlier experiments and rejected commands belong in dated evidence/scratchpads, not a second command manual. All commands below run from this Windows project; the helper carries out the Pi work.

**Normal recording now includes seven streams:** BME680, SCD4x, MLX90640 thermal, PMS5003, camera, original I2S microphone and additional RODE USB microphone. Both mics are required by normal start/preparation. A missing/busy RODE fails setup/start; it does not silently drop back to six. [Verified integration test](../evidence/2026-09-06-dual-audio/README.md).

| Scenario / what to tell Codex | Maintained command or section | Result |
| --- | --- | --- |
| "Prepare the Pi / run the normal all-sensor test" | `python -X utf8 -B scripts/ops/prepare_pi_recording.py` | Verify connection, record 30 seconds with all seven streams, validate on Pi, open ready terminal; raw stays on Pi |
| Inspect current setup without recording | `python scripts/ops/rig_control.py check` | Paths, devices and installed two-microphone support; not a data-quality test |
| Start all sensors for a manual experiment | [Step 4: exact start-and-watch line](#4-windows--codex-start-the-actual-experiment-and-view-it-live) | Both mics plus the other five streams; continues until `stop` |
| Start a bounded recording with all sensors | `python scripts/ops/rig_control.py start --seconds 30 --snapshot-interval 10` | Same seven-stream start path; automatically stops/saves; use `watch` to view; preparation above additionally validates |
| Reopen live readings | `python scripts/ops/rig_control.py watch` | Viewing only; Ctrl+C closes viewing and leaves recording running |
| Stop/save the controlled experiment | `python scripts/ops/rig_control.py stop` | Stops the recorder and both owned mic processes, finalizes files on Pi |
| Inspect run state | `python scripts/ops/rig_control.py status` | Finished/active state and recorder exit code |
| Explicitly download/check a saved session | `python scripts/ops/rig_control.py fetch` | Copies all raw files, checks hashes and both audio files; keeps Pi originals |
| New test with explicit automatic raw download | `python scripts/ops/rig_control.py health --seconds 30 --snapshot-interval 10` | Seven-stream capture then fetch/check; use preparation when raw should stay on Pi |
| Compare front/side RODE pickup | [Quick directionality comparison](#quick-frontside-microphone-comparison-at-home) | Two bounded microphone-only samples at fixed gain and distance; indicative room comparison |
| Inspect RODE alone | `python -X utf8 -B scripts/ops/usb_microphone_test.py inspect` | Current identity, format and gain; no recording or adjustment |
| Check software after code changes | `python -B -m unittest discover -s tests -p "test_*.py"` | Local regression tests with simulated hardware; does not start sensors or alter networking |
| Install an explicitly reviewed recorder update | `python scripts/ops/rig_control.py install` | Maintenance only: verify idle state and known source versions, back up the existing Pi recorder copies, then install the repository source; follow with normal preparation |
| "We are at the robot and ready to set up the mic" | [Robot setup procedure below](#first-cooking-robot-recordings-with-the-rode-microphone) | Codex executes an iterative physical/record/check/adjust/listen procedure using bounded RODE tests, then checks the chosen settings with all sensors |

`status`, `watch`, `stop` and `fetch` accept `--run-id` to select a specific controlled session. Keep the printed run ID; their default is the latest standard-controller run. Standalone RODE test IDs are separate and do not change that latest full-session selection.

**What the RODE helper does:** it identifies the mic, records a bounded sample, stores condition notes and current settings, measures levels/clipping/zero gaps/errors, and optionally retrieves a hash-checked listening copy. `--gain-db N` applies the explicit gain requested for that test. **It does not detect room/robot conditions or choose the best settings automatically.** Codex drives the comparisons and adjustment decisions; the human provides mounting/operating conditions and listening feedback. The home recordings and +12 dB result are saved evidence, not an automatic universal "normal-room" preset. Normal recording preserves the mic's current setting.

## 1. HUMAN / CODEX: connect the laptop, hotspot and Pi

- Bring this laptop, the assembled rig with its original SD card and usual Pi power supply, and a USB stick if you plan to copy recordings that way. Keep the sensor wiring intact; use the [wiring reference](#wiring-reference---human-with-power-disconnected) only when needed.
- Connect the **laptop** to home/company Wi-Fi or Ethernet **with internet access**. At the company, use a connection where hotspot sharing and Tailscale are allowed.
- On the laptop, open **Windows Settings -> Network & internet -> Mobile hotspot**. Set **Share my internet connection from** to the working Wi-Fi/Ethernet connection, **Share over** to Wi-Fi, and turn **CookingRig** **On**. Keep its existing name/password. Keep the laptop awake and preferably plugged in. [Windows hotspot instructions](https://support.microsoft.com/en-us/windows/experience/connectivity-networking/use-your-windows-device-as-a-mobile-hotspot).
- Power the **Pi** with its usual supply and allow it to boot and join. Windows should show the Pi as a connected hotspot device. Credentials are already saved on both devices; you do not enter the company's Wi-Fi password on the Pi for this route.
- Keep sensor airflow and camera/thermal views clear. Start with the rig stationary. Disconnect power before changing GPIO wiring or the camera ribbon.

**Already configured and tested at home:** `CookingRig`, 2.4 GHz/WPA2; Pi profile `CookingRig-laptop`, autoconnect enabled. The original home Wi-Fi profile is retained. The Pi may stay on another working saved network if it was already connected; Codex can identify/switch it if needed. Do not repeat hotspot provisioning or reset SSH keys each day. The company network and laptop/Pi reboot behavior still need their first field check.

## 2. WINDOWS / CODEX: check the connection and setup

Open **Windows PowerShell**. In each new window, start in the project folder:

```powershell
Set-Location 'C:\Users\valen\Documents\Code\sensor_recording'
$Tailscale = 'C:\Program Files\Tailscale\tailscale.exe'
& $Tailscale status
& $Tailscale ping --c 3 --timeout 5s cooking-pi
python scripts/ops/rig_control.py check
```

Continue when the Pi is reachable and `check` reports **`"issues": []`**. This checks access, recorder/environment paths, device availability and snapshot support; it does not yet prove sensor readings are usable. If `capture_pids` lists an existing recorder, inspect it before starting another. For failures, use [recovery](#recovery---only-if-something-fails) below.

**Optional Pi desktop:** open **[Raspberry Pi Connect](https://connect.raspberrypi.com/)**, sign in with the existing **Raspberry Pi ID**, select **cooking-pi -> Connect via -> Screen sharing**. Use this to see its desktop or copy files with its file manager. Recording commands remain in Windows. **[Tailscale Machines](https://login.tailscale.com/admin/machines)** is the separate network/device-status page; it does not show the desktop.

## 3. WINDOWS / CODEX: record a 30-second test with live readings

Paste this **one line**:

```powershell
python scripts/ops/rig_control.py start --seconds 30 --snapshot-interval 10; if ($LASTEXITCODE -eq 0) { python scripts/ops/rig_control.py watch }
```

It starts all seven streams and immediately displays live text if startup succeeded. The Pi **stops and saves automatically** after the requested duration; no manual stop/save is needed. **No recording files are downloaded.** Keep the printed run ID so you can identify this test later.

| Live output | What to look for |
| --- | --- |
| `heartbeat` about every five seconds | Increasing BME/SCD/thermal/PMS/camera counts and no repeated read errors |
| `LIVE SENSOR SNAPSHOT` about every ten seconds with these commands | Latest temperature, humidity, pressure, gas resistance, CO2, particles and thermal values, with units and reading age |
| `fresh` / `STALE` / `n/a` | Recent / old / not yet available; a cached value is not necessarily a new sample |
| Camera / audio lines | Saved image count and audio process/file status; these are not a live picture or sound-level measurement |

The explicit `--snapshot-interval 10` controls how often the latest measured values are printed; it does not enable/disable recording or change how often sensors are sampled. The Windows controller already prints value snapshots every **five seconds** if this option is omitted. Keep **10** in the commands for your preferred display timing. The first snapshot appears after initialization and its interval, not immediately at launch.

SCD4x normally updates about every five seconds, more slowly than several other streams. Allow startup to finish before judging missing values. Initialization consumes part of the requested duration, so streams need not contain exactly 30.000 seconds.

**HUMAN:** speak/clap and move a hand through the camera/thermal view during the test. Before a real experiment, confirm successful completion and review images, thermal view and sound on the Pi or from a transferred copy. Live text alone does not establish framing, sound quality or calibration. When you run this manual command yourself, file checks in step 6 are separate. The Codex preparation skill additionally runs basic checks on the Pi after this test, without downloading raw recordings.

## 4. WINDOWS / CODEX: start the actual experiment and view it live

For a recording you will stop manually, paste this **one line**:

```powershell
python scripts/ops/rig_control.py start --seconds 0 --snapshot-interval 10; if ($LASTEXITCODE -eq 0) { python scripts/ops/rig_control.py watch }
```

It prints the new run ID and opens the live view. Files stay on the Pi. The recorder continues if the viewer, browser, SSH connection or laptop disconnects, provided the Pi stays powered and the recorder remains healthy.

| Change in the start command | Effect |
| --- | --- |
| `--seconds 0` | Record until you run `stop` |
| `--seconds 120` | Stop and save automatically after about two minutes |
| `--seconds 300` | Stop and save automatically after about five minutes |
| `--snapshot-interval 10` (already included above) | Show measured-value snapshots about every ten seconds; duration, sampling and heartbeat timing are unchanged |

**Ctrl+C ends the live viewer only. It does not stop recording.** To reopen the viewer after leaving it or reconnecting:

```powershell
python scripts/ops/rig_control.py watch
```

`watch`, `status`, `stop` and `fetch` default to the **latest run started by this helper**, including a test. To select an older run, add `--run-id` followed by its actual printed ID. The helper does not control a recorder started separately outside it.

## 5. WINDOWS / CODEX: stop and save on the Pi

For a manual-duration recording, press **Ctrl+C** to leave the viewer, then run:

```powershell
python scripts/ops/rig_control.py stop
```

Alternatively, run it in a second Windows PowerShell window after entering the project folder, leaving the viewer open in the first. `stop` interrupts the identified recorder cleanly, waits for saving to finish (including thermal data), and reports the session path. **It does not transfer files.** Wait for successful completion before copying or shutting down.

For a positive duration such as 30 or 120 seconds, stop/save already happens automatically. To confirm either kind of run finished:

```powershell
python scripts/ops/rig_control.py status
```

Expect **`State: finished`** and **`Recorder exit code: 0`**. A completed process with a nonzero code needs investigation. If stop is pending, keep the Pi powered and ask Codex to inspect it.

Completed session folders are on the Pi under **`/home/valle/Documents/cooking_arm/logs/session_YYYYMMDD_HHMMSS/`**. Both microphones belong to that same session: `audio.wav` / `audio_meta.json` / `audio_arecord.log` for I2S and `audio_usb.wav` / `audio_usb_meta.json` / `audio_usb_arecord.log` for RODE. The metadata includes identity, host launch/stop bounds and completion state; RODE metadata also snapshots current mixer settings. The raw waves use separate device clocks, so equal sample rates do not prove synchronized samples. Each new capture has a different folder; retain the run ID and reported path. No separate save command is needed.

## 6. HUMAN / CODEX: optionally bring the files to the laptop

You can leave completed recordings on the Pi and transfer them later. Choose one route below when needed.

**USB stick — your usual route:**

- After successful stop/save, plug the stick into the Pi. In the Pi desktop file manager, open `/home/valle/Documents/cooking_arm/logs/` and copy the **entire correct session folder** to the stick. Codex can identify the folder from the run ID.
- Wait for the copy to finish, safely eject the stick on the Pi, then plug it into the laptop.
- Copy the session folder into **`C:\Users\valen\Documents\Code\sensor_recording\raw_logs\pi_sessions\`**.
- Ask Codex to compare all file paths/sizes/hashes against the Pi source and run the raw sensor checks. Keep the Pi originals until verification is complete. Verification needs the Pi online again or a source hash manifest prepared before unplugging; source hashes are small text, not the full recording.

USB transfers use no mobile data for the files. Speed depends on the stick and connection; USB is not automatically faster than local Wi-Fi. No `fetch` is required for this route.

**Optional network transfer and validation:**

```powershell
python scripts/ops/rig_control.py fetch
```

This copies the selected completed run, compares every relative path/size/SHA-256, and runs the seven-stream raw-data checker and creates review previews. It keeps the Pi original and refuses unfinished/failed runs or conflicting local files. A partial previous download requires inspection instead of a blind overwrite. Use `--run-id` for an earlier recording.

| Laptop folder | Contents |
| --- | --- |
| `raw_logs\pi_sessions\session_...` | Original CSV, thermal NPZ, JPEG, WAV, metadata and recording log files |
| `output\rig_control\rig_...` | Hash/validation reports, `thermal_review.png`, normalized I2S listening copy and original-amplitude `rode_listen_16bit.wav` |

Read the report's status, warnings and notes; inspect images/thermal view and listen. The I2S preview is a normalized mono listening copy; its raw stereo stays unchanged. The RODE preview retains original amplitude; its raw mono 24-bit file stays unchanged. Do not compare the loudness of a normalized I2S preview against an unnormalized RODE preview as a gain measurement. `HEALTH FILE CHECKS PASS` means basic file checks passed, not sensor calibration or robot readiness.

**Optional shortcut for a new test AND automatic download:** `python scripts/ops/rig_control.py health --seconds 30 --snapshot-interval 10`. This starts another capture, then fetches/checks it. Use step 3 when you want the files to remain on the Pi. On limited phone data, defer `fetch` and `health`.

## 7. HUMAN / CODEX: finish and pack away

Complete step 5 for any active capture, finish any copies, and safely eject the USB stick. Then send a normal Pi shutdown **from Windows PowerShell**:

```powershell
ssh -o BatchMode=yes -o ConnectTimeout=8 -o StrictHostKeyChecking=yes valle@cooking-pi "sudo -n shutdown -h now"
```

The connection ending is expected, but a connection error alone is not proof of shutdown. If it failed to authenticate or send the command, resolve that before unplugging. Allow the Pi to finish shutting down and disk activity to stop before disconnecting power. You can then turn off the laptop hotspot and pack the rig. Next time, start at step 1; SSH cannot power on an unplugged Pi.

---

**Everything below is reference material. The daily steps above are the complete operating sequence.**

## Connection concepts and moving location

| Term | Practical meaning for this rig |
| --- | --- |
| Wi-Fi / Ethernet | Gives a device network access. The Pi needs its own connection, here to the laptop hotspot |
| Hotspot | The laptop's small Wi-Fi network, sharing its existing internet with the Pi. It supplies connectivity, not electrical power |
| Tailscale | An encrypted private network between enrolled devices, including across different physical networks |
| SSH | Securely runs commands on the Pi; the Windows helper uses your existing SSH key automatically |
| SCP | Copies files over SSH; used by `fetch` |
| tmux | Keeps the recording session alive on the Pi; managed by the helper |

The SSH identity is **`valle@cooking-pi`**: Linux user `valle` on computer `cooking-pi`. Pi Tailscale IP: **`100.114.46.72`**; laptop: **`100.69.90.63`**. Ordinary Wi-Fi/location changes preserve this identity and the installed keys. Local addresses such as `192.168.137.68` can change; they are not the startup target. [Tailscale addressing](https://tailscale.com/docs/concepts/ip-and-dns-addresses).

The normal route needs both devices online with Tailscale connected; they need not share the same Wi-Fi. At the company, the laptop joins company internet and the Pi joins the saved CookingRig hotspot. Direct company Wi-Fi/Ethernet or a phone hotspot are alternatives if needed. An offline Pi cannot be configured through SSH until it has some working connection. The historical `.local`/LAN SSH route failed during recovery; offline local SSH is not a tested fallback here.

Your setup uses **ordinary OpenSSH over Tailscale**, not the separate feature named Tailscale SSH. On the [Machines page](https://login.tailscale.com/admin/machines), rows are enrolled computers, not open SSH sessions: **online** means reachable through Tailscale, **offline** means check power/network/client, and **expired** means authorization needs renewal. A listed device does not prove its SSH or sensors work. [Tailscale overview](https://tailscale.com/docs/concepts/what-is-tailscale).

## Phone hotspot and data use - optional alternative

A phone hotspot has not been configured/tested in this workflow. If needed, turn it on and join it on the Pi while another working access route is available, then save its name/password. The phone need not run Tailscale merely to provide internet; Tailscale remains on laptop and Pi. The Pi still needs its usual power supply.

- Sharing home/company internet through CookingRig uses **no phone data**. If the Pi uses cellular internet and the laptop is on a separate network, traffic between them crosses the phone connection.
- Recording saves locally on the Pi. SSH commands and periodic text snapshots are small compared with audio/images; Tailscale and other software still generate background traffic. Exact phone usage has not been measured.
- The verified 30-second hotspot test produced about **35 MB** of files. Copying similar captures across cellular can consume the allowance quickly. Defer network downloads, desktop streaming, updates and cloud sync on a small mobile plan; compare phone data counters before/after a short trial.
- If the laptop also uses the phone hotspot, mark that Wi-Fi **Metered** in Windows. This reduces some background use but is not a hard cap. [Windows metered connections](https://support.microsoft.com/en-us/windows/experience/connectivity-networking/metered-connections-in-windows).
- SSH/SCP can use a local network without mobile traffic, but Tailscale may use an internet relay, and even a direct connection can cross the internet. Do not assume zero cellular use from the word `direct`; use USB or a verified local transfer route. [Connection paths](https://tailscale.com/docs/reference/device-connectivity).

## Recovery - only if something fails

### Cannot reach the Pi

| Symptom | What to do |
| --- | --- |
| CookingRig off or no Pi client shown | Check laptop internet/hotspot/awake state and Pi power/boot. Keep the saved SSID/password. If Pi joined another saved network, Codex can inspect it |
| Laptop Tailscale says `NeedsLogin` | In the same PowerShell window from step 2, run `& $Tailscale up`, then finish the existing GitHub `muhuuh` sign-in. This logs in the laptop only |
| Pi offline or expired on Tailscale Machines | Restore Pi network or renew its authorization in the admin page. The previous extension was recovery, not a daily startup step; check the current expiry before acting |
| Tailscale ping works but SSH/check fails | Have Codex inspect SSH service/access/authentication. Ping alone is not a successful login |
| No route to Pi at all | Human uses local display/keyboard, working Ethernet, or another saved network to restore first access; remote tools cannot fix a wholly offline Pi |

**If a new network really is needed:** while the Pi has working access, use its desktop network icon to select the new Wi-Fi and enter credentials there. Switching Wi-Fi may disconnect the current session. If already offline, use local access or Ethernet first. Company username/certificate/browser-login networks need the company's setup instructions. Retain the existing saved home/hotspot profiles. [Pi network setup](https://www.raspberrypi.com/documentation/computers/configuration.html#connect-to-a-wireless-network).

### SSH password or key failure

If the existing laptop public key needs restoring, run this in your own Windows terminal:

```powershell
powershell.exe -NoProfile -File 'C:\Users\valen\Documents\Code\sensor_recording\scripts\ops\restore_pi_ssh_key.ps1'
```

Enter the Pi Linux password for `valle` at the terminal prompt; typing is hidden. Keep passwords/private keys out of chat. The helper adds the public key while preserving other authorized keys. For `REMOTE HOST IDENTIFICATION HAS CHANGED`, verify the actual Pi identity; do not remove the saved host key just because Wi-Fi changed.

### Sensor, recorder or copy problem

| Symptom | Action |
| --- | --- |
| Existing/unfinished capture | Use step 5 status and step 4 watch. Stop the known run cleanly; ask Codex to inspect an external/crashed recorder before another start |
| Snapshots absent | `check` should report snapshot support; use a positive snapshot interval. The recorder with snapshots was already installed on 2026-09-06 |
| BME fails at `0x76`, then succeeds at `0x77` | Expected address fallback for this rig |
| Repeated errors, STALE values or missing stream | Preserve logs; have Codex diagnose that sensor before changing wiring or packages |
| PMS/mic device name changed | Codex identifies the current device and adjusts the verified setting; do not guess a new port |
| Audio looks active but sounds wrong | Review sound. Stereo channel 1 is normally silent; channel 0 carries this microphone |
| Partial copy/hash mismatch | Keep both copies; Codex inspects and recovers the partial folder |
| Stop still pending | Keep Pi powered; inspect status/logs. Thermal data needs clean recorder completion to be written from RAM |

**Software update is a recovery/maintenance action, not daily setup.** Codex can use `python scripts/ops/rig_control.py install` after reviewing a known recorder change, then repeat the setup check. It backs up both Pi recorder copies and refuses unknown/divergent versions. A refusal needs comparison/merge, not a forced overwrite.

## Quick front/side microphone comparison at home

The RODE VideoMic GO II has a supercardioid pickup pattern: it reduces off-axis sound, with no hard 45-degree boundary. The [manufacturer guide](https://rode.com/en-us/user-guides/videomic-go-ii) describes front pickup and reduced side/rear pickup; the [polar plot](https://edge.rode.com/pdf/products/849/VideoMic%20Go%20II_ds_V2.pdf) shows its frequency-dependent response. This quick speech test is not a calibrated polar-pattern measurement or a guarantee of robot-noise separation. There is no selectable narrower pickup mode. Gain and pad change recording level/headroom; HPF changes low-frequency content for all source directions. A 75/150 Hz HPF trial may help rumble but can remove cooking information, so compare only after placement tests and preserve the unfiltered baseline. Pi access to internal pad/HPF/boost is still unverified; do not imply those settings were changed by these home tests.

1. Codex checks current recording/device status and RODE gain using the existing commands above. Preserve active recordings. Keep gain and processing unchanged across the pair.
2. Human keeps the microphone fixed and places their mouth about 50 cm from it, at the same height, directly in front. Mark/reference distance consistently. Confirm readiness before starting.
3. Codex runs `python -X utf8 -B scripts/ops/usb_microphone_test.py record --seconds 40 --label direction_front_0deg --notes "[actual position, distance, source and settings]" --preview`, replacing bracketed notes with actual conditions. After the start event, give the human a clear speaking cue. Forty seconds leaves time to read that cue.
4. Human waits two seconds after the cue, then repeats the same prescribed sentence three times at a steady normal volume; no claps. Suggested sentence: "The microphone is pointing at the cooking pot. We want to hear bubbling and sizzling while the ventilation is running."
5. After completion, human moves to about 90 degrees to the side at the same distance/height, facing the mic. Confirm readiness. Codex repeats the same command with label `direction_side_90deg`, actual side notes and unchanged settings.
6. Check both captures, verify gain equality and compare the same complete spoken words at original amplitude. Have the human confirm candidate listening clips if boundaries/content are uncertain. Whole-file levels include waiting and pauses; different spoken text or unequal source loudness prevents interpreting a simple level difference as microphone rejection.
7. Save run IDs, actual human corrections, method and limitations in the existing microphone evidence/task notes. Original raw/reports remain preserved; add a correction record instead of rewriting acquisition history. For a more controlled follow-up, replay the identical recorded source from a fixed speaker at fixed volume, changing only microphone angle while holding its acoustic position as consistently as practical. Indoor reflections remain part of that room test.

## First cooking-robot recordings with the RODE microphone

**Resume here at the robot.** On 2026-09-06 at home, the RODE recorded mono 48 kHz/24-bit successfully. The human listened to the +12 dB repeat and reported a very clear, loud voice from about **25 cm**. Three samples still reached full scale during a short event near 34 seconds; its exact source was not confirmed. This establishes connection, capture and home speech clarity. **Pot-sound pickup, ventilation interference, mounting and robot gain have not been accepted.** Current home gain is +12 dB; do not treat it as the robot setting.

The objective is to hear changes in the **cooking pot** while the real machine and ventilation operate. Raising gain increases both pot and machine sound. It cannot separate them. Start by improving the pot-to-microphone geometry and mechanical isolation, then set gain for the loudest normal operating events.

### 1. Human positions the mic; Codex verifies access

- Use the usual Windows/hotspot/SSH steps 1-2 above. Inspect and preserve any active recording before network, microphone or gain changes. If the rest of the rig needs its normal preparation, complete that separately first; it now tests both microphones along with the other five streams. The USB tests below require the rig recorder and RODE endpoint to be idle.
- Human uses the existing microphone shockmount and approved mounting points, aims the microphone's front/long axis toward the active cooking area in the pot, and measures the actual capsule-to-pot distance and angle. Start at the nearest permitted clear position; the home's 25 cm speech distance is not a prescribed pot distance.
- Keep the mic out of direct ventilation jets and away from heat, steam/condensate, splashes and moving parts. Secure the USB lead with strain relief without transmitting cable vibration to the mic. Do not mount it directly on a vibrating pot or motor frame. The human verifies mechanical clearance and permitted environmental exposure with the robot operator.
- Photograph/label candidate position **P1**. If needed, compare **P2**, changing only angle or distance at a time. Avoid placing the dominant ventilation source on the same axis as the pot where the machine permits. Directional pickup reduces unwanted sound; it does not guarantee isolation inside a reflective machine.
- Human operates ventilation, heat, utensils and robot actions under the machine's normal operating rules. Codex records and analyses. Never switch off required ventilation or defeat interlocks to obtain a quieter sample.

From Windows PowerShell in sensor_recording:

```powershell
python -X utf8 -B scripts/ops/rig_control.py check
python -X utf8 -B scripts/ops/usb_microphone_test.py inspect
```

Expect the usual rig `issues: []`, no active capture, RODE USB `19f7:001c`, its named ALSA device, mono 48 kHz capture and `capture_status: closed`. Inspect the current gain every time after reconnect/reboot; persistence has not been established. Stop and diagnose a missing/busy device rather than selecting a default or stopping someone else's recording.

### 2. Establish gain and device-processing context

Use native **mono, 48 kHz, S24_3LE**. The standalone helper uses the verified RODE device and bypasses desktop software mixing. It applies no software normalization, noise reduction, compressor or automatic gain to the raw recording. Its 16-bit preview retains original amplitude. The mic's own DSP is a separate setting.

**Proposed first robot trial: 0 dB capture gain**, the lowest value exposed by this unit's ALSA control. It is not mute and is not a measured robot optimum. The first recording command below sets it explicitly; subsequent commands omit `--gain-db` to retain the same setting. Leave gain fixed across each comparison. Increase in **3 dB steps** only if the loudest representative process has ample headroom and the pot signal needs a higher recording level. Repeat the same conditions after each change. A gain change alone will not improve the pot-to-fan ratio.

For the initial research baseline, prefer known neutral processing: automatic gain, compression, noise gate, high-frequency boost and high-pass filtering off. **The Pi helper does not expose or prove the current internal pad/filter/boost settings.** Record them as unknown until checked. If needed, while no capture is active, the human connects the mic to Windows and checks it in RODE Central, records the settings/firmware, then reconnects it to the Pi and repeats inspection/capture. Do not assume settings survive a reconnection, and do not install/update firmware merely to prepare a recording.

The manufacturer's USB controls include a **-20 dB pad** for loud inputs, **75/150 Hz high-pass options**, and a peak LED indicating input overload. If 0 dB still clips or sounds overloaded, inspect the LED and use the pad/placement options through the manufacturer workflow, then retest. Do not claim that changing ALSA gain proves the preamp cannot overload. High-pass filtering may remove useful low-frequency cooking information along with rumble: first fix airflow/vibration, preserve a baseline, and compare a filter only if evidence supports it. [RODE user guide](https://rode.com/en-us/user-guides/videomic-go-ii).

### 3. Record separate, labelled machine conditions

Run **one command at a time** after the human establishes that condition. Replace the bracketed note fields with observed values; never present placeholders as measurements. Keep position, gain, ventilation setting and playback volume fixed for comparisons. Avoid speaking over diagnostic cooking intervals; announce/record event timing separately.

| Order | Human establishes | Duration and purpose |
| --- | --- | --- |
| A | Robot installed and idle, no cooking; lowest ventilation state permitted for that condition | 45 s: mounted background baseline; record which systems remain running |
| B | Normal ventilation, no cooking, same mount | 45 s: ventilation-only comparison; include the highest normal fan setting in another labelled run if it differs |
| C | Normal machine actuation/stirring with a suitable operator-approved load, no cooking where practical | 45-60 s: identify motor, utensil and chassis vibration separately; skip if this condition is not permitted |
| D | Representative cooking with required ventilation; identify stages such as heating, simmering/boiling or frying only when part of the actual process | 60-90 s per stage: assess pot sounds and the loudest expected events under real conditions |
| E | Repeat A/B/D at the candidate chosen from listening and levels | Confirm repeatability after gain/position changes; do not compare different gains as an acoustic placement improvement |
| F | Accepted candidate during representative normal operation | 180 s: longer standalone stability check; a full cooking-cycle recording remains a later acceptance step |

Example A (sets the **trial** gain to 0 dB):

```powershell
python -X utf8 -B scripts/ops/usb_microphone_test.py record --seconds 45 --label robot_idle --gain-db 0 --notes "P1; distance=[cm]; angle=[degrees]; mount=[details]; fan=[permitted setting]; robot=idle; pot=[load]; pad=[state]; HPF=[state]; boost=[state]" --preview
```

Example B (keeps the same gain):

```powershell
python -X utf8 -B scripts/ops/usb_microphone_test.py record --seconds 45 --label robot_ventilation --notes "P1; distance=[cm]; angle=[degrees]; fan=[normal setting]; robot=[state]; pot=[load]; no cooking; pad=[state]; HPF=[state]; boost=[state]" --preview
```

Example D (the human starts and operates the cooking process):

```powershell
python -X utf8 -B scripts/ops/usb_microphone_test.py record --seconds 60 --label robot_cooking --notes "P1; distance=[cm]; angle=[degrees]; fan=[setting]; recipe=[name]; stage=[stage]; load=[amount]; heater=[setting]; stirring=[state]; event times=[notes]; pad=[state]; HPF=[state]; boost=[state]" --preview
```

Use distinct descriptive labels such as `robot_stirring`, `robot_boiling_p2` or `robot_stability`; every execution creates a unique run ID. To try another gain, add e.g. `--gain-db 3` to a new bounded test, record the change and repeat the matching baseline/process. After selecting a candidate, use `--seconds 180` for F. Allowed duration is 5-180 seconds; there is no indefinite mode in this diagnostic.

The helper prints a start event and ten-second progress, then the actual gain, source notes, levels and checks. **This USB diagnostic is a foreground bounded test, unlike the tmux rig recorder.** Keep the connection open until it returns. Ctrl+C/disconnection may leave a partial Pi test; inspect it before retrying. A positive duration normally stops/saves automatically. It never starts robot motion or the general sensor recorder.

Raw 24-bit audio, error log and report stay under `/home/valle/Documents/cooking_arm/logs/microphone_tests/<run_id>/`. Windows JSON reports are under `output/usb_microphone/<run_id>/`. `--preview` explicitly downloads and hash-checks only the derived 16-bit WAV (about 5.8 MB per minute); omit it on a limited connection and review later. Preserve Pi originals and all rejected candidates. Reports include actual gain before/after, source notes, one-second levels and hardware/capture checks. Raw is not automatically downloaded.

### 4. Review and adjust before calling it ready

Codex checks duration/frames, format, capture errors, USB/power evidence, signal/zero runs and clipping. Exit **0** means basic file/signal checks passed; **2** means a saved report needs attention (including clipping); **1** means a command/capture failure. No exit code alone approves cooking audio. Use headphones and the original-amplitude previews at the same comfortable playback volume.

| Finding | Next action |
| --- | --- |
| Any full-scale/clipped samples, overload LED or audible distortion | Preserve the sample. Reduce gain and repeat the same representative event; at 0 dB inspect pad/position and internal overload. Do not normalize a clipped file and call it repaired |
| Loudest expected peaks have little room left | As an initial project target, aim for loudest representative peaks around **-12 to -6 dBFS**, with zero clipped samples. Keep extra room for unpredictable events. This is a commissioning target, not a calibration or manufacturer guarantee |
| Quiet pot sound is masked by ventilation although peaks are safe | Improve position/aim and airflow isolation; compare P1/P2 at matched gain and conditions. Increasing gain or normalizing previews scales both sounds |
| Low rumble/knocks follow fan or motor operation | Check mount, cable contact and airflow. Compare mounted idle, ventilation and actuation samples before considering filtering |
| Clear speech/claps but indistinct cooking changes | Home/impulse checks are insufficient. Repeat real cooking stages and improve placement; a loud clap is not the acceptance source |
| New USB errors, missing frames or interrupted capture | Preserve evidence and diagnose connection/power/load before accepting another sample |

Accept the **standalone robot audio configuration** only when representative cooking changes can be identified by listening with normal ventilation, expected loud events retain headroom without clipping, basic capture checks pass, and a repeat plus 180-second test reproduce the result. Record the actual quiet/loud cooking stages tested; do not claim coverage of an untested full cycle or machine speed. A fan-only versus cooking comparison can guide listening/level/spectral inspection, but is not a calibrated signal-to-noise measurement unless source conditions support that calculation. These recordings measure a waveform and digital levels, **not calibrated sound-pressure level in dB SPL**.

For every accepted/rejected run, retain run ID, time/location, pot/load/recipe/stage, fan/motor/heater settings, measured distance/angle, mount/cable/windshield/photo ID, gain and known DSP/firmware, important event times, clipping/level results and the human listening verdict. Use `--notes` for conditions known before capture; Codex adds later listening/context to a separate review record beside the JSON without rewriting raw evidence. Update the [microphone backlog](../../plans/usb_microphone_backlog.md) and [scratchpad](../scratchpads/usb_microphone_scratchpad.md) with the chosen configuration and unresolved limits.

**After selecting the robot microphone settings:** run the normal seven-stream preparation test once, at those settings, before handing over the manual all-sensor start command. Both microphones are already integrated and have passed a short concurrent home test. A representative full cooking cycle and precise audio/sensor synchronization remain unverified. Audio metadata records separate host launch bounds; the two microphone clocks are independent and no sample alignment/drift correction is applied. Do not reset the selected robot gain to the home value.

At the company, a useful Codex prompt is: **"We are now in front of the cooking robot and ready to set up the microphone."** Codex should then resume this section and the latest microphone scratchpad/backlog, inspect current state, guide the human through the labelled tests, adjust between runs, save the accepted configuration and run the all-sensor check. No command selection or reconstruction is required from the human.

## Wiring reference - HUMAN, with power disconnected

### Before touching the connections

- If the Pi is running, stop recording cleanly, then ask Codex to send a clean shutdown remotely after recording has stopped.
- Wait for shutdown and disconnect Pi power and any separately powered sensor supply before moving GPIO wires or the camera ribbon.
- Keep intact assembled wiring in place; trace it against the tables. Photograph and label the harness before changing it.
- Locate **physical pin 1** from the board marking and [official GPIO reference](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#gpio). When running, `pinout` can help if installed. Do not infer pin 1 from a loose board photograph's orientation.

Physical pins are the numbered metal contacts. GPIO numbers name the Pi's programmable signals. A **bus** is a communication interface using several pins/wires: I²C shares SDA/SCL between addressed sensors; I²S carries microphone audio. **UART** sends serial data on TX/RX; this rig reaches the PMS UART through its USB adapter. Power and ground connections are separate from those data signals.

**Physical pin numbers and GPIO numbers differ.** Physical pin **3** is **GPIO2**; physical pin **12** is **GPIO18**. Tables below always give the physical pin first.

### Shared I²C: BME680, SCD4x, MLX90640

I²C uses shared data (SDA) and clock (SCL) wires. These three sensors connect **in parallel**, with common ground. Use the existing distribution board/breadboard or suitable connectors to split the wires; do not force several loose terminals onto one header pin.

| Terminal on each compatible sensor breakout | Pi physical pin | Signal |
| --- | --- | --- |
| `VIN` / `VCC`, after confirming the breakout accepts 3.3 V | **1** | 3.3 V supply |
| `GND` | **6** | Ground |
| `SDA` / data | **3** | GPIO2 / I²C SDA |
| `SCL` / clock | **5** | GPIO3 / I²C SCL |

| Sensor | Expected address | Physical confirmation |
| --- | --- | --- |
| BME680 | `0x76` or `0x77`; archived rig used `0x77` | Identify BME680 and its labelled I²C terminals |
| SCD4x | `0x62` | Confirm SCD40/SCD41-family board, not the SCD30 proposal |
| MLX90640 | `0x33` | Identify thermal array; keep its view unobstructed |

The power row describes compatible **breakout boards**, not arbitrary bare components. Connect a power input, not an output such as `3Vo`. Verify supply/pull-up configuration if a board differs from the original rig. Pi GPIO signals use 3.3 V logic. Manufacturer references: [BME680](https://learn.adafruit.com/adafruit-bme680-humidity-temperature-barometic-pressure-voc-gas/python-circuitpython), [SCD4x pinouts](https://learn.adafruit.com/adafruit-scd-40-and-scd-41/pinouts), [MLX90640](https://learn.adafruit.com/adafruit-mlx90640-ir-thermal-camera/python-circuitpython).

### SPH0645 I²S microphone

I²S is the audio interface, separate from the I²C sensor bus.

| Microphone terminal | Pi physical pin | Signal |
| --- | --- | --- |
| `3V` | **1** (shared 3.3 V rail) | 3.3 V |
| `GND` | **6** (shared ground rail) | Ground |
| `BCLK` | **12** | GPIO18 / bit clock |
| `LRCL` / `WS` | **35** | GPIO19 / left-right clock |
| `DOUT` | **38** | GPIO20 / audio data into Pi |
| `SEL` | **6** / ground for the historical setup | Select active channel **0** |

If `SEL` is intentionally connected to 3.3 V, use active channel **1**. Do not leave it floating. The recorder keeps **two channels**, even with one microphone; one silent channel is expected. `--audio_active_channel` records which channel downstream checks should use; it does not change wiring. See [manufacturer wiring](https://learn.adafruit.com/adafruit-i2s-mems-microphone-breakout/raspberry-pi-wiring-test) for the microphone breakout.

### Additional RODE VideoMic GO II USB microphone

On **2026-09-06**, a RODE VideoMic GO II was connected by USB-C to USB as a **second microphone**. The SPH0645 I2S microphone remains the existing recorder's audio source. USB `19f7:001c`, ALSA ID `II` (card 3 in that boot), recorded mono 48 kHz/24-bit. The human confirmed very clear, loud speech at about 25 cm with **+12 dB** gain, reduced from +24 dB during testing. Three samples clipped in a short event; cooking-robot acceptance and gain persistence remain untested. See the [first-robot procedure](#first-cooking-robot-recordings-with-the-rode-microphone) for the next session.

The RODE is **included in the standard seven-stream recording/preparation commands above**, alongside the original I2S mic. Do not apply the I2S two-channel/silent-channel assumption to its mono stream. Device numbers may change on reconnect/reboot. Continue onsite acceptance from the [microphone backlog](../../plans/usb_microphone_backlog.md) and [bench evidence](../evidence/2026-09-06-usb-microphone/README.md) to tune and accept the actual robot environment.

### PMS5003 through the CH340 USB-to-serial adapter

| Connection | Destination |
| --- | --- |
| PMS `VCC` / 5 V input | **Pi physical pin 2 or 4**, using the original verified 5 V supply arrangement |
| PMS `GND` | Pi ground, e.g. shared ground rail from **pin 6** |
| Adapter `GND` | Same common ground as PMS |
| PMS `TX` | Adapter **RX** |
| PMS `RX` | Usually disconnected for this recorder's receive-only workflow; if used, adapter TX only after verifying 3.3 V logic |
| Adapter USB plug | A Pi **USB port**; no fixed socket number required |

Power is **5 V**, serial data is **3.3 V logic**. A CH340 label alone does not prove adapter TX voltage. Do not combine two power sources on VCC or treat an adapter's 5 V supply pin as data. Use the labels/documented pinout on the PMS cable breakout; wire colours and bare connector orientation are not recorded in this repo. Keep the air inlet/outlet open. [Manufacturer electrical/wiring reference](https://learn.adafruit.com/pm25-air-quality-sensor?view=all).

This rig uses **USB serial**, not Pi GPIO TX/RX pins 8/10. Its Linux device was `/dev/ttyUSB0`; that name can change after reconnecting devices.

### Camera ribbon, power and network

- On **Pi 5**, use a camera-capable **CAM/DISP0 or CAM/DISP1** ribbon connector and the cable appropriate to the Pi and camera. The original socket is not recorded in the repo; preserve the installed socket when possible.
- With power disconnected, release the latch gently, insert the ribbon straight in the orientation specified for that board/camera, then close the latch. Check both ends. The blue backing is not a universal orientation rule. Follow the [official camera connection instructions](https://www.raspberrypi.com/documentation/accessories/camera.html).
- The recorder uses the default camera (`Picamera2()`), with a `rpicam-still` / `libcamera-still` fallback. It has no camera-index option. Start with **one camera**. A USB webcam is not a drop-in equivalent for this script.
- Use the rig's known working Pi power supply and cooling. Keep that arrangement for initial tests until an appropriate regulated robot power connection is verified.
- The verified remote route is Tailscale over the Pi's Wi-Fi/Ethernet connection. A USB power cable between laptop and Pi does not establish this SSH workflow.

## Verified configuration and test evidence

These are **recorded results from September 5-6, 2026**, not a claim that a powered-off rig is currently online.

| Item | Verified setup |
| --- | --- |
| Pi | Raspberry Pi 5 Model B Rev 1.0, Debian 13.3 |
| Pi Python | `/home/valle/Documents/cooking_arm/.venv/bin/python`, Python 3.13.5 |
| Recorder | `/home/valle/Documents/cooking_arm/code/rasp_pi/record_session_pi.py`; legacy flat copy matched |
| Mic | `hw:2,0`, stereo S32_LE, 48 kHz, active channel 0; `googlevoicehat-soundcard` |
| PMS | `/dev/ttyUSB0`; adapter `/dev/serial/by-id/usb-1a86_USB2.0-Serial-if00-port0` |
| Camera | imx708, index 0, 4608 x 2592 JPEGs |
| I²C | BME680 `0x77`, MLX90640 `0x33`, SCD4x `0x62`; earlier scans sometimes omitted SCD4x despite working reads |

The [inherited test evidence](../evidence/2026-09-06-migration/README.md) records the September 5-6 bench tests: timed/manual capture and full-file hash checks; CookingRig reconnect; the thermal startup correction; and a clean 30-second preparation with all six streams passing. That preparation ran from the older project. The migration report distinguishes those historical results from checks performed in sensor_recording.

Combined-capture thermal throughput was about **1 Hz**, below the configured 4 Hz. Framing, listening, controlled sensor-response/calibration, laptop/Pi reboot behavior and the company network remain separate acceptance checks, tracked in the [rig readiness backlog](../../plans/rig_readiness_backlog.md).

## Before a robot test - HUMAN and CODEX

Photograph/label the harness, secure mounts and strain relief, verify regulated power, keep air/view paths open, and route wires away from joints/heat. First repeat the recording workflow with the robot stationary, then during a short human-operated movement. Review vibration, camera framing, sound, baselines and data gaps; document mounting/environment changes alongside the session. Keep test recordings labelled separately from any future research dataset.

Codex controls sensor recording from the laptop. The human operates the robot and decides when movement is safe. These commands do not activate autonomous motion or inference.

## Copyable Codex prompt

```text
Use $prepare-pi-recording to get the rig ready. The Pi is powered and the laptop has
internet. Enable/check CookingRig, verify the Pi connection and run the 30-second
sensor test with 10-second value snapshots. Check saved data on the Pi without
fetching raw files. If the basic checks pass, open PowerShell in the sensor_recording project
with my manual recording command displayed. Leave the actual experiment for me to
start. Use sensor_rig_restart_guide.md as the only operator guide.
```

Software references for Codex: [preparation helper](../../scripts/ops/prepare_pi_recording.py), [hotspot helper](../../scripts/ops/rig_hotspot.ps1), [Windows controller](../../scripts/ops/rig_control.py), [remote operations](../../rasp_pi/rig_remote_control.py), [recorder](../../rasp_pi/record_session_pi.py), [raw checker](../../scripts/ops/check_rig_capture.py), [active backlog](../../plans/rig_readiness_backlog.md), [working notes](../scratchpads/rig_readiness_scratchpad.md).
