# Kiln FPV · technical design

## Ownership and units

There is one evolving six-degree-of-freedom state. The renderer samples it. No visual physics body integrates it again. Sample input with monotonic timestamps. Quantize a held input to successive 1 ms ticks. Retain fractional time between frames and count discarded ticks on a hitch. Reset clears the accumulator, controller state, velocities, battery, contacts, audio and presentation history.

Coordinates are SI, right-handed. At zero attitude the nose points along −Z, up is +Y and right is +X. A local-to-world quaternion is stored as w,x,y,z in flight code and x,y,z,w at the engine boundary. Attitude is independent of camera uptilt. Stick roll, pitch and yaw range from −1 to +1. Positive means bank right, nose down, turn right. Throttle is 0 to 1. Pilot-axis rates are in deg/s. Body angular velocity is in rad/s. Motor order is rear right, front right, rear left, front left.

The receiver adapter produces calibrated channels once. Safety takes precedence over any saved mode. Loss, focus changes and input changes require deliberate recovery. The controller reads channels and sensor feedback, computes four motor drives and never writes directly to the pose. Host motion uses rigid-body integration and resolves swept contacts before the next sensor sample. Collision comes from the same local geometry as the visible world. Any non-solid detail must be intentional.

## Stable identities

Use immutable IDs for site, pad, component, airframe and controller profile. Pilot labels are editable. Each airframe references its own configuration and camera. External configuration is data only. Settings copied from a real quad must go through a whitelist and preview, with no physical device access. Save separate analog and HD layouts and separate radio calibration. Keep world seed and component values distinct from measured evidence.
