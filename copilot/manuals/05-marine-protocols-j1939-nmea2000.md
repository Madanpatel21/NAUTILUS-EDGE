# Demo Manual — Marine Protocols: SAE J1939 and NMEA 2000 (NAUTILUS EDGE simulator profile)

> DEMO CORPUS: synthetic excerpts written for the NAUTILUS EDGE simulation (simulator SPN/PGN profile — verify layouts against SAE J1939-71 and the NMEA 2000 document set before real-ECU interop). Not an OEM manual.

## J1939 diagnostic trouble codes (DM1)

On SAE J1939, active diagnostic trouble codes (DTCs) are reported with DM1: a lamp/status byte followed by packed 3-byte DTCs, each carrying a Suspect Parameter Number (SPN), Failure Mode Identifier (FMI) and occurrence count. Above one DTC the message is fragmented with the BAM (Broadcast Announce Message) transport protocol. In the NAUTILUS EDGE simulator profile, the twin's TEMP_HIGH alarm maps to SPN 110 (engine coolant temperature) FMI 2 (data erratic/intermittent or incorrect).

To diagnose: request DM1 (PGN 65262) and read the full DTC list before clearing anything. "Previously active" codes (lamp byte history) tell you whether the fault is current or intermittent. A monitor that only decodes the first frame will miss every DTC after the first when BAM fragmentation is in use — always reassemble the full transport-protocol message first.

## J1939 address claiming and requests

Nodes claim an address at power-up with the address-claimed message (PGN 60928); a node that loses arbitration must renumber or remain silent. Engine ECUs commonly claim source address 0. The Request PGN (59904) asks any node to broadcast a PGN such as EEC1 (61444, active errors and speed/torque) or EFL/P1 (65263, fluid levels and pressures). If EEC1 speed disagrees with the tachometer, suspect the speed signal path (magnetic pickup air gap, tone wheel damage) before suspecting the ECU.

## NMEA 2000 engine data

NMEA 2000 engine rapid updates (PGN 127488) carry speed, boost, coolant temperature and oil pressure; the static message (PGN 127489) carries hours, oil level and alternator voltage. Longer PGNs use fast-packet fragment groups flagged by a sequence counter in the first data byte. A monitor that misreads fast-packet framing — for example treating the frame index byte as a fragment count — will scramble multi-frame data such as position (PGN 129029) while single-frame PGNs appear fine. Always validate the reassembled length and sequence before trusting values.
