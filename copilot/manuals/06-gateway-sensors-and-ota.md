# Demo Manual — Gateway, Sensors and Firmware Updates (NAUTILUS EDGE simulator profile)

> DEMO CORPUS: synthetic excerpts written for the NAUTILUS EDGE simulation. Not an OEM manual — replace with the vessel's official manuals before any operational use.

## Sensor disconnected or implausible readings

Fieldbuses and ADC inputs report disconnected sensors in characteristic ways: Modbus registers returning timeouts, CAN signals frozen at their last value, ADC channels pinned at full scale or at the -999 sentinel used by the simulator twin. A single implausible channel with all sister channels normal is a sensor/cabling fault until proven otherwise. Check connector seating and cable damage first (vibration chafes looms), then substitute a known-good sensor, then check the gateway channel configuration.

In the twin, a disconnected asset reports online=false, health 0, and a SENSOR_DISCONNECTED alarm, and its frozen values must not be trusted for trend decisions. Quarantine the channel in the monitoring summaries so one dead sensor does not drag fleet averages.

## Gateway store-and-forward

The NAUTILUS EDGE gateway buffers telemetry locally (SQLite) and forwards opportunistically, so a network outage appears as delayed timestamps, not lost data — as long as buffer capacity is not exceeded. If the backend shows a gap, check gateway buffer depth and watchdog kick counts before suspecting the sensors. A gateway that reboots repeatedly (watchdog resets rising) usually has a task stall or a failing storage medium, not a sensor problem.

## Firmware updates (OTA) and rollback

NAUTILUS EDGE firmware updates are delivered as signed bundles (sha256-pinned payload, HMAC-signed manifest in the simulator; production uses Ed25519 plus secure boot). The device writes the new image to the inactive A/B slot, verifies it, and boots it pending a self-test confirmation; failure to confirm rolls back to the previous known-good image. A device that reports the old version after an update has either failed verification, failed its boot self-test and rolled back by design, or never received the bundle — check the update status field before repeating the campaign. Fleet rollouts proceed canary-first: one device updates and confirms before the rest are touched, and a canary failure halts the campaign with the remaining devices untouched.

## IACS UR E26/E27 and advisory-only operation

NAUTILUS EDGE is an advisory monitoring and diagnostics system: it raises alarms and maintenance recommendations and must never be wired as a control input to propulsion or protection systems. Cyber-resilience mapping for IACS UR E26 (ship systems) and E27 (system suppliers) is tracked in the project roadmap; the simulator implements signed updates, role-based access, and audit logging as the corresponding controls. Any request to use copilot or AI outputs to change machinery setpoints must be refused and escalated to the responsible engineer.
