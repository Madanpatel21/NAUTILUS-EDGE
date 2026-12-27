#include "nautilus_core.h"
#include <time.h>
#include <unistd.h>
#include <string.h>
static nau_virtual_sensor_t *g_vs;
static uint64_t now_ms(void){ struct timespec ts; clock_gettime(CLOCK_MONOTONIC,&ts); return (uint64_t)ts.tv_sec*1000ULL+ts.tv_nsec/1000000ULL; }
static nau_status_t read_sensors(nau_sensor_frame_t *out){ if(!g_vs||!out) return NAU_EINVAL; nau_virtual_step(g_vs,out); return NAU_OK; }
static nau_status_t uart_write(const uint8_t *b,size_t n){ (void)b;(void)n; return NAU_OK; /* stdout capture in sim builds */ }
static nau_status_t uart_read(uint8_t *b,size_t n,size_t *got){ if(got) *got=0; (void)b;(void)n; return NAU_OK; }
static void wd(void){}
static float adc(int ch){ (void)ch; return 1.65f; }
nau_hal_t nau_posix_hal(void){ nau_hal_t h; h.read_sensors=read_sensors; h.uart_write=uart_write; h.uart_read=uart_read; h.now_ms=now_ms; h.watchdog_kick=wd; h.adc_read_raw=adc; return h; }
nau_status_t nau_posix_attach_virtual(nau_virtual_sensor_t *s){ if(!s) return NAU_EINVAL; g_vs=s; return NAU_OK; }
