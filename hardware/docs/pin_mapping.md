# Pin mapping — DRAFT, verify against exact board datasheets before wiring
## STM32 node (Nucleo-144 F767ZI-class or custom board) — candidate
| Function | Peripheral | Notes |
|---|---|---|
| CAN FD to gateway | FDCAN1 PD0/PD1 (alt) | SN65HVD230 transceiver, 120Ω termination switchable |
| RS-485/Modbus (option) | USART2 PD5/PD6 | MAX3485, isolated option |
| UART debug | USART3 + USB-UART (CP2102N) | SWD header retained |
| I2C accel/temp | I2C1 PB6/PB7 | ADXL345-class + TMP117-class |
| SPI spare / ADC | PA0..PA3 ADC1+DMA | current shunt amp, pressure 4-20mA via shunt |
| Status LED / buzzer | PE3 / PE5 | — |
## ESP32 node (ESP32-DevKitC / WROOM-32 module)
UART2 GPIO16/17, I2C GPIO21/22, ADC1 GPIO34-39 (input-only), CAN via MCP2515+SPI (ESP32 TWAI on GPIO4/5 candidate — verify conflict with strapping pins).
## Power
24 V ship input → fused + TVS → isolated DC-DC 24→5 V → LDO 5→3.3 V (STM32/ESP32/sensors). Reverse-polarity FET. Budget ≤8 W node. **All values to be re-derived from chosen part datasheets in KiCad ERC review.**
