# Demo Manual — Vibration, Bearings and Rotating Equipment (NAUTILUS EDGE simulator profile)

> DEMO CORPUS: synthetic excerpts written for the NAUTILUS EDGE simulation. Thresholds match the simulator twin (VIB_HIGH above 7.1 mm/s RMS). Not an OEM manual — replace with the vessel's official manuals before any operational use.

## Vibration high (VIB_HIGH)

In the simulator profile, a VIB_HIGH advisory alarm is raised when overall vibration exceeds 7.1 mm/s RMS. Rising vibration is the earliest commonly available warning of bearing wear, misalignment, imbalance, or looseness. Causes to investigate in order: deteriorated or worn bearings, shaft misalignment after maintenance, coupling wear, impeller or propeller fouling/damage causing imbalance, and soft foot or loose mounting bolts.

To check: trend vibration against load and speed — vibration that grows with speed suggests imbalance, while vibration that is present at all speeds suggests looseness or a bearing defect. Listen at each bearing housing with a mechanic's stethoscope (or electronic stethoscope) and compare sides. Check lubrication state and temperature at the bearing in question; a hot bearing plus rising vibration together justify planning a stop at the next safe opportunity. In the twin, wear raises vibration roughly with the square of the wear parameter and is the dominant fault driver.

Advisory actions: increase monitoring frequency, take a manual vibration reading to confirm the installed sensor, and schedule inspection. Do not rely on a single sensor: replace or reseat a suspect accelerometer and see whether the reading follows the sensor or stays with the machine.

## Bearing wear and lubrication

Rolling-element bearings fail progressively: spalling and clearance growth first raise high-frequency vibration, then overall RMS, then temperature. Oil analysis showing rising wear-metal counts confirms the path. Greased bearings can fail from over-greasing as easily as from starvation — follow the specified quantity and interval. In the simulator, bearing wear (the wear fault knob) simultaneously raises vibration, raises temperature slightly, reduces oil pressure, and pulls the composite health score down.

## Misalignment and coupling faults

Misalignment shows strongest vibration in the axial direction and at twice running speed. It typically appears after maintenance disturbing the shaft line: check coupling element condition, soft foot, and alignment readings from the last overhaul. Soft foot (a mounting foot not in contact with the baseplate) mimics misalignment and must be corrected first because shimming against a soft foot will not hold alignment.

## Vibration sensor faults

A vibration sensor with a damaged cable, loose magnet mount, or wrong mounting pad resonance can report high or noisy values while the machine is healthy. Confirm with a portable analyser at the same point and direction before condemning the machine. Frozen vibration values (identical repeated readings) indicate a stuck sensor or dead channel rather than a steady machine.
