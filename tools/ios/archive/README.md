# Kiln iOS source archive

The working Northbank source through NB4 R1 is on [ios/northbank](https://github.com/cjchaffin/fpv-sim/tree/ios/northbank). Its [engineering guide](../../../docs/iOS-Northbank.md) covers the app, map pipeline and tests. This branch preserves additional source from earlier Apple experiments.

| Milestone | Source and checks |
| --- | --- |
| Native cockpit prototype | [UIKit and SceneKit](https://github.com/cjchaffin/fpv-sim/tree/cedf1ece4dba28010b2862c92f284923b17bc222/tests/ios) |
| K5 1.0.0 | [Device source](https://github.com/cjchaffin/fpv-sim/tree/65009b2dce798205468b2624da43949f5022b351) and [later Simulator checks](https://github.com/cjchaffin/fpv-sim/tree/ios/k5-simulator) |
| Northbank NB1 1.0.1 | [Device source](https://github.com/cjchaffin/fpv-sim/tree/232be5ab176c68e0b530d3c42b8b6f1fe8077bfd) and [export guide](https://github.com/cjchaffin/fpv-sim/blob/232be5ab176c68e0b530d3c42b8b6f1fe8077bfd/docs/iOS-Northbank.md) |
| Northbank NB4 R1 1.0.5 | [Source and host tests](https://github.com/cjchaffin/fpv-sim/tree/4c946cd6a393df6cc4abe58a03fa38ad1cf7496e) |

## Device archives

Run the checks from this directory with Python 3. Supply an absolute path to the unsigned archive. They inspect the files without running the app. The Northbank check also compares the game pack and map with the original NB1 digests.

    python3 -B K5/check_ipa.py /path/to/Kiln-K5-unsigned.ipa
    python3 -B check_nb1.py /path/to/Northbank-source /path/to/Kiln-Northbank-NB1-unsigned.ipa

For the second command use a clean, trusted NB1 checkout at 232be5a. The check loads its verifier. The K5 build wrapper fetches its own pinned checkout and uses a temporary build directory on an Apple silicon Mac. Review the script and SDK prerequisites before building.

## Historical experiments

GateC contains the early ARM64 replay code including the Gate B memory bridge experiment, the shell compatibility fix for macOS Bash 3.2, and the comparison tool reused for the flight session and cockpit. These are historical sources. The replay scripts expect generated binary fixtures from the original experiments. These files and build outputs are excluded. Unchanged firmware sources and src/flight/Flight.hpp came from [977bddb](https://github.com/cjchaffin/fpv-sim/tree/977bddb). Use the archived GateB header for that experiment.

Use the [Apple CI instructions](../../../docs/Apple-CI.md) for the maintained test harness. Keep test profiles isolated and use synthetic controls and virtual firmware only.
