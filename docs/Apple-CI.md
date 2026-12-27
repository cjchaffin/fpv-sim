# Apple ARM64 replay checks

[Apple parity gates](../.github/workflows/apple-gates.yml) runs two independent jobs on GitHub-hosted Apple silicon. One uses the macOS SDK. The other boots an available iPhone Simulator and uses a separate Simulator SDK build. The job log records the Xcode and SDK versions, booted runtime and Mach-O platforms.

Pushes to `ci/apple-gates` or `main` trigger the workflow when the workflow, `tests/ios/`, `firmware/` or `src/flight/Flight.hpp` changes. The workflow must be on the default branch for manual dispatch. Until then use **Re-run all jobs** on an existing run to retest that commit.

## What a pass means

- **A** checks the ABI 1 layout and 2,000 generated input records. The full firmware-free fixture runs after B using output already verified against the frozen Windows SHA-256. The negative tests reject six corruptions. This ordering avoids shipping the raw Windows recordings.
- **B** runs the actual Betaflight controller in two fresh processes. Both 2,000-tick streams must match each other and the Windows digest. Eight additional verified runs report median and nearest-rank P95 wall time including launch, setup and descriptor checks. Simulator timings include the launch through simctl.
- **C** links the same SDK's firmware with the checked-out flight model. It runs the RC5 launch, axis pulses and wind/recovery cases in two fresh processes each. Every 3,000-tick stream must match the corresponding Windows digest. The verifier checks tick order, arming intervals, failsafes and clients. A single changed byte fails parity, even if the numerical difference would fall within a tolerance.

The harness checks for transport imports, a Mach-O parameter registry and strong EEPROM and locking symbols. Each replay also inspects its own descriptors for IPv4 and IPv6 sockets at ticks 0, 1000 and 1850. Sampling cannot exclude transient sockets between checkpoints.

## Reproduction

On an Apple silicon Mac with Xcode, an available iOS Simulator runtime, Git, CMake and Python 3, run from the repository root.

```sh
bash tests/ios/ci.sh macosx
bash tests/ios/ci.sh iphonesimulator
```

Each invocation fetches the six public Git revisions in [Build-Firmware.ps1](../firmware/Build-Firmware.ps1) into a fresh temporary directory, then configures CMake with disconnected FetchContent. Only disposable copies receive the Apple bridge and firmware patches. No signing credentials, external AI service, physical radio or private files are required.

The expected digests in [vectors.py](../tests/ios/vectors.py) come from the frozen Windows ABI 1 and RC5 recordings. Investigate mismatches with the original Windows references before revising any baseline. CI reports hashes and status and leaves generated recordings on the ephemeral runner. It cannot locate the first differing byte without those reference files.

These are synthetic flight-core checks. They do not validate a signed iPhone build, sustained device performance, the game renderer, touch or radio input.
