/* ESP32 HAL implementation skeleton (Arduino-ESP32 / ESP-IDF).
 * Host compile = stub returning NAU_EIO. On target: ADC1, Wire(I2C), UART2,
 * TWAI CAN or MCP2515/SPI, esp_task_wdt, esp_timer milliseconds, MQTT/TLS client. */
#include "nautilus_core.h"
#include <string.h>
static nau_status_t esp_read(nau_sensor_frame_t*o){ if(!o) return NAU_EINVAL; memset(o,0,sizeof(*o)); o->sensor_online=0; return NAU_EIO; }
static nau_status_t esp_uart_write(const uint8_t*b,size_t n){ (void)b;(void)n; return NAU_EIO; }
static nau_status_t esp_uart_read(uint8_t*b,size_t n,size_t*g){ (void)b;(void)n; if(g)*g=0; return NAU_EIO; }
static uint64_t esp_now(void){ return 0; /* TODO: esp_timer_get_time()/1000 on target */ }
static void esp_wd(void){ /* TODO: esp_task_wdt_reset() on target */ }
static float esp_adc(int ch){ (void)ch; return 0.0f; }
nau_hal_t nau_esp32_hal(void){ nau_hal_t h; h.read_sensors=esp_read; h.uart_write=esp_uart_write; h.uart_read=esp_uart_read; h.now_ms=esp_now; h.watchdog_kick=esp_wd; h.adc_read_raw=esp_adc; return h; }
