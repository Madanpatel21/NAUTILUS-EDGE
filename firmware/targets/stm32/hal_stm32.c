/* STM32 HAL implementation skeleton.
 * Compiles on host (returns NAU_EIO — no hardware) and is the file to fill in
 * inside a CubeMX project: ADC+DMA reads, FDCAN1, I2C sensors, IWDG kick,
 * TIM2/SysTick milliseconds. Marked NAU_STM32_HW only in the Cube build. */
#include "nautilus_core.h"
#include <string.h>
#ifdef NAU_STM32_HW
/* TODO(hardware): include "stm32f7xx_hal.h" (or f4/h7 equivalent), extern handles */
static nau_status_t stm_read(nau_sensor_frame_t*o){ (void)o; return NAU_EIO; }
#else
static nau_status_t stm_read(nau_sensor_frame_t*o){ if(!o) return NAU_EINVAL; memset(o,0,sizeof(*o)); o->sensor_online=0; return NAU_EIO; /* host stub: no board attached */ }
#endif
static nau_status_t stm_uart_write(const uint8_t*b,size_t n){ (void)b;(void)n; return NAU_EIO; }
static nau_status_t stm_uart_read(uint8_t*b,size_t n,size_t*g){ (void)b;(void)n; if(g)*g=0; return NAU_EIO; }
static uint64_t stm_now(void){ return 0; /* TODO: SysTick/TIM counter on target */ }
static void stm_wd(void){ /* TODO: HAL_IWDG_Refresh(&hiwdg) on target */ }
static float stm_adc(int ch){ (void)ch; return 0.0f; }
nau_hal_t nau_stm32_hal(void){ nau_hal_t h; h.read_sensors=stm_read; h.uart_write=stm_uart_write; h.uart_read=stm_uart_read; h.now_ms=stm_now; h.watchdog_kick=stm_wd; h.adc_read_raw=stm_adc; return h; }
