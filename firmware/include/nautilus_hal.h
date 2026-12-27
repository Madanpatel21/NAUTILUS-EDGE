#pragma once
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef enum { NAU_OK=0, NAU_EIO=-1, NAU_EINVAL=-2, NAU_ETIMEOUT=-3 } nau_status_t;
typedef struct {
  float temperature_c;      /* coolant / bearing temp */
  float vibration_mm_s;     /* RMS velocity */
  float rpm;
  float pressure_bar;
  float current_a;
  float voltage_v;
  float fuel_lph;
  float flow_lpm;
  uint32_t operating_hours;
  uint64_t timestamp_ms;
  int sensor_online;        /* 1 ok, 0 disconnected (fault injection) */
} nau_sensor_frame_t;
/* HAL vtable — implemented per platform: POSIX sim, STM32, ESP32. */
typedef struct {
  nau_status_t (*read_sensors)(nau_sensor_frame_t *out);
  nau_status_t (*uart_write)(const uint8_t *buf, size_t len);
  nau_status_t (*uart_read)(uint8_t *buf, size_t len, size_t *got);
  uint64_t (*now_ms)(void);
  void (*watchdog_kick)(void);
  float (*adc_read_raw)(int channel); /* returns volts */
} nau_hal_t;
#ifdef __cplusplus
}
#endif
