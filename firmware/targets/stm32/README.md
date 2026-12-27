# STM32 target (NOT hardware-validated)
Portable core in `../../include` + `../../src/nautilus_core.c` is platform-agnostic (no malloc in hot path, C11).
HAL to implement on STM32CubeMX-generated project:
- `read_sensors`: ADC+DMA (current/voltage/pressure), I2C accelerometer (e.g. ADXL345/MPU9250-class), UART (NMEA/`$NAU,...`) or CAN FD (FDCAN1)
- `watchdog_kick`: IWDG refresh in health-check task (window watchdog optional)
- `now_ms`: SysTick / TIM2 1ms counter
RTOS mapping (CMSIS-RTOS2/FreeRTOS): AcquisitionTask (prio High, queue), ProcessingTask (AboveNormal), CommsTask (Normal), DiagTask (Low), Supervisor (watchdog+stack watermark check).
Pinout draft: see `../../../hardware/docs/pin_mapping.md`. Verify against the exact Nucleo/board datasheet before wiring — do not assume.
Build path once Cube project exists: add `nautilus_core.c` to the CubeIDE project, implement `nau_posix_hal.c` replacements in `hal_stm32.c`, run the same `test_core.c` on-target via SWO/semihosting.
