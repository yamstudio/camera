# Camera: roadmap

A draft at a high level. Nothing here is built except the CLI, and no dates are promised.

## Goal

One phone app for shooting film: meter the scene, log each frame, and later put that data into the scans.

## Intended shape

- An installable web app (PWA) that works offline, with no server or account. Data stays on the phone until exported.
- The rules in a pure C# core compiled to WebAssembly: exposure math, the frame record, validation and EXIF values.
- A Svelte and TypeScript UI that handles the camera, location, storage and files.

WebAssembly gives no extra access to the device. The core can only compute with what the browser provides, so metering depends on Safari, not on the language.

## Phases

### 0. Can the browser meter?

A throwaway page, tried on the iPhone:

- Does the camera track report exposure time and ISO?
- If not, does a captured still keep its exposure tags?
- How close is the result to a trusted meter, from dim indoor light to full sun?

Outcome: live metering, metering from a still, or no metering in the web app. In the last case, decide between a native app and keeping a separate meter.

### 1. Core

- Define the frame record, starting from the spreadsheet columns the CLI reads today.
- Port the CLI's derivations to the core, with test cases on invented data.
- Add exposure math: EV, and the aperture and shutter pairs for a given ISO.

### 2. Logger

Useful whatever phase 0 finds.

- Rolls and frames; camera and lens presets.
- Time, time zone and location filled in by the phone.
- Offline storage, and an export the CLI can read.
- Free static hosting over HTTPS.

### 3. Meter

Depends on phase 0.

- Reading with aperture or shutter priority, limited to the stops the camera has.
- Exposure lock and a calibration offset.
- Send the reading straight into a new frame.

### 4. Apply

- Write EXIF into the scans directly.
- Match scans to frames, preview the changes and keep the originals.
- Retire the spreadsheet and the Python CLI once this covers them.

## Not planned

Accounts, sync between devices, sharing, an app store release.

## Open questions

- Export format: CSV, JSON or the current spreadsheet layout.
- Where applying happens: in the browser, or in a command-line tool on the computer that uses the same core.
- Whether the Python CLI should learn to write EXIF in the meantime.
- How exports are backed up.
