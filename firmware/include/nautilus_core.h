#pragma once
#include "nautilus_hal.h"
#ifdef __cplusplus
extern "C" {
#endif
/* --- Virtual sensor generator (deterministic, seedable) --- */
typedef enum { NAU_MODE_NORMAL=0, NAU_MODE_DEGRADING=1, NAU_MODE_FAULT=2, NAU_MODE_DISCONNECTED=3 } nau_mode_t;
typedef struct { uint32_t rng; nau_mode_t mode; float degradation; uint64_t tick; float rpm_cmd; } nau_virtual_sensor_t;
void nau_virtual_init(nau_virtual_sensor_t *s, uint32_t seed, nau_mode_t mode);
void nau_virtual_step(nau_virtual_sensor_t *s, nau_sensor_frame_t *out);
void nau_virtual_set_rpm(nau_virtual_sensor_t *s, float rpm);
/* --- Filtering --- */
#define NAU_FILTER_WINDOW 8
typedef struct { float buf[NAU_FILTER_WINDOW]; float sum; uint8_t idx; uint8_t count; } nau_moving_avg_t;
void nau_ma_init(nau_moving_avg_t *f); float nau_ma_push(nau_moving_avg_t *f, float v);
float nau_median(const float *v, size_t n);
/* --- Anomaly / health --- */
typedef struct { float temp_mean, temp_std, vib_mean, vib_std; uint32_t n; } nau_baseline_t;
void nau_baseline_init(nau_baseline_t *b);
void nau_baseline_learn(nau_baseline_t *b, const nau_sensor_frame_t *f);
float nau_zscore(float mean, float stdv, float x);
typedef struct { float health_score; /*0..100*/ int temp_alarm; int vib_alarm; int sensor_fault; float wear_rate_per_hour; } nau_health_t;
nau_health_t nau_assess_health(const nau_baseline_t *b, const nau_sensor_frame_t *f);
/* --- Config & diagnostics (bounded ring log, no dynamic alloc) --- */
#define NAU_LOG_CAP 64
typedef struct { char lines[NAU_LOG_CAP][96]; uint8_t head; uint8_t count; uint32_t total; } nau_diag_log_t;
void nau_log_init(nau_diag_log_t *l); void nau_log_add(nau_diag_log_t *l, const char *msg);
const char* nau_log_get(const nau_diag_log_t *l, uint8_t i);
/* --- POSIX simulation HAL --- */
nau_hal_t nau_posix_hal(void);
nau_status_t nau_posix_attach_virtual(nau_virtual_sensor_t *s);
#ifdef __cplusplus
}
#endif
