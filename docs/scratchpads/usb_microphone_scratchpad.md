# Microphone integration handoff

Updated: 2026-09-08. Status: integration complete; cooking audio evaluation belongs to the [baseline study](../../studies/robot-baseline/README.md). [Completed topic backlog](../../plans/usb_microphone_backlog.md).

## Current handoff

Normal recordings already include I2S and RODE together. Use the [guide's mounted procedure](../descriptions/sensor_rig_restart_guide.md#mounted-robot-handoff-codex-diagnostic-human-test-human-recording) and [rig handoff](rig_readiness_scratchpad.md#current-handoff). Do not repeat completed home tests or create a separate mic archive for each cooking session.

- RODE identity19f7:001c/ALSA II; mono48kHz S24_3LE. I2S active channel0, other channel silent by design.
- September8 Central2.0.111/firmware1.1.9: pad ON, HPF/boost/direct monitoring OFF after laptop replug. App displayed75/100Hz vs manufacturer's75/150; filter left OFF. Pi cannot read internal DSP.
- Gain0..24dB verified. Pi reconnected at24 despite saved12; reapply/read back chosen gain. Both baseline sessions saved12 with zero clipping; these are not calibrated SPL or accepted cooking settings.
- Home speech clarity was accepted, but +12dB repeat still had3 clipped samples. Front/side source phrases differed; human rejected matched-clip interpretation, so no directional rejection number or strong isolation is established. Compare identical replay if that question matters later.
- Formatted dmesg timestamps once made old connection lines look new. Compare monotonic event/time bounds before attributing USB/power faults to a recording.

[Historical bench evidence](../evidence/microphone/2026-09-06-usb-microphone/README.md) and [onsite controls](../evidence/rig-readiness/2026-09-08-onsite-checks/rode_controls_ready.json) retain findings. Prior complete scratchpad and all listening previews are in the [recovery ZIP](../evidence/README.md#historical-local-path-lookup), with original run IDs. No recordings were lost. Future standalone tests go to output/operations/diagnostics/<test-id>; only explicit optional tests create them.
