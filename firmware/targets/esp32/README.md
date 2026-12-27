# ESP32 target (NOT hardware-validated)
FreeRTOS is built into ESP-IDF/Arduino-ESP32. Task map mirrors STM32: acquisition (core 1), processing, comms (Wi-Fi/BLE), diagnostics; `esp_task_wdt` supervised. HAL implementations: ADC, I2C accelerometer, UART to gateway, MQTT over TLS on hardware (currently in-process simulation only).
Secure boot v2 + flash encryption are the production path for signed OTA — see `security/`.
