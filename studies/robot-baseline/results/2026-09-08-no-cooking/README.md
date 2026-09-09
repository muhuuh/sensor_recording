# First robot baseline: running, no cooking

## The recordings are usable references, with cooling and startup drift preserved

Both September 8 recordings were copied into **sensor_recording** and pass all seven saved-stream checks. Particle readings are low, CO₂ is in the hundreds of ppm, and both microphones have a repeatable background level after the I2S startup transient. These are **provisional no-cooking references**, not fixed calibrated normal values.

The user confirms the rig was inside the running robot, with no cooking and unchanged robot settings/sensor positions. The interior is cooled: it had been open a long time before the first test and closed for some time before the second. The observed temperature decrease is consistent with that cooling history. **The cameras were intentionally not set up and were hanging loose; imaging is excluded from this baseline assessment.** Exact closure times, fan speeds and actuator cycles are unknown. This new context supersedes the earlier onsite records' unknown machine-on/off classification without rewriting those historical records.

## Two complete sessions are stored locally and excluded from Git

All paths below are relative to `C:\Users\valen\Documents\Code\sensor_recording`. The common archive for future full-session copies is **`raw_logs/pi_sessions/session_YYYYMMDD_HHMMSS/`**, regardless of whether they arrive by USB or network. Preserve the whole folder and its original name/content. See [the repository map](../../../../README.md#local-output-and-retained-evidence), [session catalog](../../../../docs/sessions.csv) and [the single operator guide](../../../../docs/descriptions/sensor_rig_restart_guide.md#6-human--codex-optionally-bring-the-files-to-the-laptop).

| Session / local start (Europe/Berlin) | Controller run | Requested / actual RODE audio | Files / bytes |
| --- | --- | --- | --- |
| `session_20260908_153709` / 15:37:09 | `rig_20260908_153708_1fa933ed` | 120 s / 118.876 s | 132 / 195,587,799 |
| `session_20260908_154145` / 15:41:45 | `rig_20260908_154145_3278a765` | 60 s / 57.875 s | 69 / 91,015,281 |

Every relative file path, size and SHA-256 matches its source under USB `D:\cooking_sessions\`; the source was rehashed after copying. Nothing was deleted from the stick. **201 files / 286,603,080 bytes** total. No Pi hash manifest accompanied the files, so this verifies USB→laptop integrity, not byte identity with the Pi. The [import receipt](import_receipt.json) points to the full local manifest. Git ignores all actual raw files and generated output, with no raw/output files tracked. Nothing was staged, committed or pushed.

## Low particles and plausible CO₂; retain each run's own reference

Values are **full-run median [minimum–maximum]**, with one observation per recorded sensor row. They describe these short runs, not normal-population or safety limits. There are 120/57 BME, 24/11 SCD and 88/43 PMS observations in the first/second run. No nonfinite or duplicate timestamp/row failures, negative particles, PM ordering violations, or broad engineering range violations were found. Source: [machine-readable statistics](baseline_summary.json) (including every full-run and late-window statistic).

| Sensor / measurement | Two-minute run | One-minute run | Interpretation |
| --- | --- | --- | --- |
| BME temperature, °C | 27.31 [27.07–27.49] | 22.15 [21.63–22.40] | Lower second run fits the cooled/closed history |
| SCD temperature, °C | 26.17 [25.10–29.07] | 21.62 [20.36–23.66] | Both runs still cooling; avoid treating as equilibrium |
| BME relative humidity, % | 41.28 [40.96–42.61] | 43.50 [43.35–44.54] | Keep this sensor's reference separate |
| SCD relative humidity, % | 62.91 [55.08–66.40] | 58.97 [55.11–61.87] | Substantial difference from BME; cause not isolated |
| BME pressure, hPa | 954.94 [954.91–954.96] | 954.77 [954.73–954.79] | Stable within each run; local absolute pressure, not sea-level pressure |
| BME gas resistance, kΩ | 259.7 [73.4–391.4] | 308.2 [97.4–568.7] | Strong startup/drift; not a gas concentration |
| SCD CO₂, ppm | 562.5 [550–597] | 540 [511–549] | Plausible low-background readings; uncalibrated absolute accuracy |
| PMS PM1, µg/m³ | 1 [0–1] | 0 [0–1] | Near the bottom of the reported scale |
| PMS PM2.5, µg/m³ | 3 [1–5] | 2 [0–4] | Low counts; small differences do not prove a real change |
| PMS PM10, µg/m³ | 4 [2–6] | 3 [1–5] | Low reported particle mass |

The plots align each run at its own start; they do not represent simultaneous recordings. Gas startup transients and SCD cooling/humidity drift are visible, while particles remain low. This makes a fresh, settled lead-in tomorrow more useful than subtracting one pooled number from today's recordings.

![Sensor time series](sensor_trends.png)

PMS atmospheric fields are the primary comparison fields; CF=1 fields are preserved and happen to match in these runs. The manufacturer's standard-PM2.5 low-range consistency specification is ±10 µg/m³, so a 1–2 µg/m³ difference here warrants caution, not a claim of improved air quality. This specification is not an uncertainty calibration for each atmospheric reading. [Plantower PMS5003 manual, pp. 3 and 13–14](https://www.aqmd.gov/docs/default-source/aq-spec/resources-page/plantower-pms5003-manual_v2-3.pdf).

## Cooling explains the direction of temperature change; humidity and gas still need settling

The BME median falls **5.16 °C** between runs, and the SCD falls within each run. Given the user's cooled-enclosure context, this is consistent with thermal equilibration rather than evidence by itself of failed temperature sensors. It does not prove which sensor is closest to true air temperature. At SCD sample times, SCD humidity is **12.8–25.2 percentage points above BME** in run 1 and **10.6–18.3 points above** in run 2. Cooling can change relative humidity, but it does not establish that this disagreement is correct. Keep both channels, do not average or automatically offset them. Sensirion recommends determining device-specific temperature compensation in the final installation at thermal equilibrium; airflow and nearby self-heating matter. [Sensirion integration guidance](https://sensirion.github.io/python-i2c-scd4x/api.html#sensirion_i2c_scd4x.device.Scd4xDevice.set_temperature_offset).

BME gas resistance initially drops sharply, then rises in both runs. Heater/measurement startup is a plausible contributor; the exact cause is not proven from these files. Raw resistance is not VOC ppm, CO₂, or a universal air-quality score. Bosch distinguishes raw resistance from processed air-quality output. [Bosch data interpretation](https://community.bosch-sensortec.com/knowledge-base-pg631enp/post/bme680-sensor-data-interpretation-0Jq43xmXXWMwr6B).

The **last 30 seconds of each stream** provide the following provisional comparison values. These windows are separately anchored to each stream's last timestamp and are not certified steady state. The JSON also retains full-run and after-30-second alternatives.

| Late-window reference | Two-minute run | One-minute run |
| --- | --- | --- |
| BME gas median; empirical p05–p95 | 281.7 kΩ; 276.8–288.2 | 314.7 kΩ; 305.9–323.8 |
| Gas residual slope | +10.7 kΩ/min | +29.1 kΩ/min |
| CO₂ median; empirical p05–p95 | 565 ppm; 563.6–567.4 | 542 ppm; 523.8–542 |
| PM2.5 median; empirical p05–p95 | 3 µg/m³; 2–3 | 1 µg/m³; 0–2 |
| PM10 median; empirical p05–p95 | 3 µg/m³; 2–5 | 2 µg/m³; 1–3 |

The late gas medians differ by **11.7% despite no cooking**, and both still rise. That is a concrete warning against calling a similar future change a cooking effect without a matched lead-in. CO₂ readings are plausible, but pressure/altitude compensation and sensor calibration were not read back for this analysis; the recorder source does not set these parameters. Do not infer settings from defaults.

## Both microphones preserve a repeatable background, with an I2S startup transient

These levels use the untouched WAV amplitudes: AC RMS is signal energy after removing its constant offset; dBFS is relative to digital full scale, **not calibrated sound-pressure level**. I2S channel 0 is active; the second channel is unused. RODE is mono 48 kHz/24-bit with **+12 dB capture gain in both saved metadata files**. Last prior laptop-app settings were pad ON, HPF OFF, boost OFF; internal DSP was not read back from the Pi during these runs.

| Audio measure | Two-minute run | One-minute run |
| --- | --- | --- |
| RODE AC RMS, full run | −47.85 dBFS | −48.16 dBFS |
| RODE AC RMS, excluding first 5 s | −47.87 dBFS | −48.14 dBFS |
| RODE peak, full run | −30.57 dBFS | −35.06 dBFS |
| I2S AC RMS, full run | −40.74 dBFS | −38.95 dBFS |
| I2S AC RMS, excluding first 5 s | −44.07 dBFS | −43.97 dBFS |
| I2S peak, full run | −14.28 dBFS | −16.36 dBFS |
| Clipped samples, either microphone | 0 | 0 |

RODE levels differ by only **0.27 dB** after excluding the first five seconds. I2S differs by **0.09 dB** with that same exclusion, versus 1.79 dB over whole recordings: its short opening transient distorts the full-run average more in the shorter recording. The exclusion is an explicit analysis choice, not a raw-data edit. Longest exact-zero sequences are 6 I2S samples and 1 RODE sample; no ≥10 ms zero-filled gaps or logged audio overruns were found.

The upper plots expose the transient and the otherwise similar background. The lower plots show full-run spectra, including that transient: both microphones contain a strong feature near **227–229 Hz**, with RODE also showing a feature near **453–455 Hz**. These are repeatable spectral features; the responsible motor, fan or other source has not been identified.

![Raw audio levels and spectra](audio_baseline.png)

Saved candidate profiles under `output/studies/robot-baseline/baseline-20260908/<session>/audio*_noise_psd.npz` contain mean, median and percentile power spectra, plus **`after5_mean_psd` / `after5_median_psd`** excluding startup. Adjacent `audio*_levels_1s.csv` files preserve the level timeline. The mean is energy-oriented; the median is more resistant to brief events. People are visible in sampled camera images, and speech/handling intervals have not been annotated or auditioned; neither profile is certified pure machine noise.

For later cooking audio, compare band energy and spectra at the same microphone gain, DSP settings, placement and robot state. A background power estimate can support cautious spectral suppression on a derivative. **Directly subtracting today's waveform from tomorrow's waveform is not valid**: the noise realization and phase differ, and the two devices also have independent clocks. Over-suppression can remove useful cooking sound and introduce artifacts. Validate any later denoising by listening to original and processed cooking clips; separation quality cannot be tested before cooking audio exists. [Spectral subtraction assumptions and artifacts](https://pyroomacoustics.readthedocs.io/en/pypi-release/pyroomacoustics.denoise.spectral_subtraction.html).

## Imaging is preserved but excluded from this test's assessment

The user clarified that the cameras were not set up and were hanging loose. Their views are **not a test failure or an accepted thermal/cooking-scene baseline**. All 180 thermal frames and 177 JPEGs passed file checks and are preserved unchanged. Diagnostic image statistics remain in the JSON for completeness, but are excluded from baseline recommendations; no thermal chart is needed for this study. The original private contact sheet is preserved only in the ignored recovery ZIP; the current runner does not create camera contact sheets.

For capture timing, BME is about 1 Hz, SCD 0.2 Hz and PMS 0.74 Hz. PMS maximum gaps are 3.14 / 2.37 seconds, with no logged PMS errors. The manufacturer describes variable reporting intervals, so uneven spacing is not automatically missing data. Thermal throughput of 1.04 / 0.99 Hz remains a previously known performance limitation; camera suitability is outside this test's scope.

## Next: record a real cooking session

1. Address the **known power-bank undervoltage**, then follow the normal mounted-robot preparation and human-test procedure. Both saved runs have zero logged sensor read errors, but that does not clear the power issue. This task did not contact or change the Pi.
2. Recheck RODE gain and processing after reconnect; record sensor placement, door state/time closed, cooling/ventilation, robot state and power source. Preserve today's reference if anything changes, and label the new conditions. Imaging remains outside today's baseline; any future camera setup needs its own reference.
3. Record the planned **real cooking session**. If practical, include a few minutes of the closed, running robot before cooking in that same continuous recording. This is an optional within-session reference, not a separate required baseline test. Mark when cooking begins; if there is no lead-in, use today's references with their stated limits. A fixed wait does not prove equilibrium.
4. Mark heating, food addition, stirring and other relevant stage times. Compare each sensor to the settled pre-cooking interval in that same run, retaining today's two sessions as historical background references. Use absolute deltas for particles/CO₂/temperature/RH and a gas-resistance ratio or log-ratio; keep absolute raw values too. Do not use percent changes from near-zero PM values or invent universal thresholds from two short records.
5. For audio, select a reviewed background interval without speech/handling, compare the raw levels/spectra, and test any suppression only on a derivative. Cook-related changes must be assessed against normal machine variation; today provides no cooking signal-to-noise or separation-quality result.

Outstanding questions are exact enclosure closure timing, fan/actuator state, sensor compensation/calibration and microphone placement suitability. The priority is useful real cooking data; the within-session lead-in is an optional improvement to interpretation.

## Reproduce and audit

The [study runner](../../analyze.py) owns all calculations. See the [study entry point](../../README.md) and [explicit configuration](../../study.json). A fresh run verifies retained input hashes, invokes the saved-capture checker, writes useful derivatives and provenance to a unique ignored run, then verifies raw hashes again. No prior output is required. One JSON retains all numeric windows; redundant CSV/notebook/thermal-plot companions were retired to the one-time recovery ZIP without losing those measurements. Success logs duplicating validation JSON are omitted. The selected local run is baseline-20260908; new runs do not overwrite this retained report. The full input manifest remains beside the report.

The maintained saved-capture checker ran on each local copy with `--no-previews --require-usb-audio`, exit 0 for both. Full reports remain under `output/studies/robot-baseline/baseline-20260908/<session>/capture_validation.json`. Additional analysis checks cover timestamp order, nonfinite values, exact duplicate rows, broad ranges, PM ordering, logs, audio payload length, clipping and zero gaps. FFT power normalization is checked against time-domain windowed energy. No interpolation is used to invent extra samples; the humidity cross-check alone interpolates BME to SCD timestamps for paired differences. Quantiles describe observed spread, not confidence intervals; samples are temporally correlated and the last-30-second SCD windows contain only seven/six readings. Causal effects, calibration, listening acceptance and full cooking-cycle reliability remain untested.
