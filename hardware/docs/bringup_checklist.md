# Hardware bring-up checklist (future physical prototype — NOT yet executed)
- [ ] Re-verify every MPN against current datasheet; ERC/DRC clean in KiCad; peer review sign-off
- [ ] Unpopulated board: continuity, shorts on 24V/5V/3.3V rails
- [ ] Bench supply current-limited: power-up, measure each rail
- [ ] SWD attach, blink LED, clock/UART console
- [ ] Per-sensor: I2C scan, known-value checks (ice-point temp, dead-weight pressure, shaker/reference accel)
- [ ] CAN loopback → two-node arbitration; Modbus RTU against simulator (same vectors as `protocols/tests`)
- [ ] Run `test_core.c` on-target; watchdog starvation test; 72 h soak with fault injection
- [ ] Signed-firmware update + rollback drill (A/B slots)
Do not fabricate 3D renders from unverified layouts: KiCad 3D export is generated after layout DRC passes (see `hardware/kicad/README.md`).
