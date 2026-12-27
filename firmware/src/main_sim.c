#include "nautilus_core.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
int main(int argc,char**argv){
  uint32_t seed = argc>1?(uint32_t)strtoul(argv[1],NULL,10):42u;
  int steps = argc>2?atoi(argv[2]):600;
  nau_mode_t mode = NAU_MODE_NORMAL;
  const char *m = argc>3?argv[3]:"normal";
  if(!strcmp(m,"degrading")) mode=NAU_MODE_DEGRADING;
  else if(!strcmp(m,"fault")) mode=NAU_MODE_FAULT;
  else if(!strcmp(m,"disconnected")) mode=NAU_MODE_DISCONNECTED;
  nau_virtual_sensor_t vs; nau_virtual_init(&vs,seed,mode); nau_posix_attach_virtual(&vs);
  nau_hal_t hal=nau_posix_hal();
  nau_baseline_t base; nau_baseline_init(&base);
  nau_moving_avg_t filt; nau_ma_init(&filt);
  nau_diag_log_t log; nau_log_init(&log);
  printf("timestamp_ms,tempC,vib_mm_s,rpm,pressure_bar,current_A,voltage_V,fuel_lph,flow_lpm,health,temp_alarm,vib_alarm,sensor_fault\n");
  for(int i=0;i<steps;i++){
    nau_sensor_frame_t f; if(hal.read_sensors(&f)!=NAU_OK) return 2;
    hal.watchdog_kick();
    if(f.sensor_online){ nau_baseline_learn(&base,&f); nau_ma_push(&filt,f.temperature_c); }
    nau_health_t h=nau_assess_health(&base,&f);
    if(h.temp_alarm) nau_log_add(&log,"WARN temperature anomaly");
    if(h.vib_alarm) nau_log_add(&log,"WARN vibration anomaly");
    if(h.sensor_fault) nau_log_add(&log,"ERR sensor disconnected");
    printf("%llu,%.2f,%.2f,%.1f,%.2f,%.2f,%.2f,%.2f,%.1f,%.1f,%d,%d,%d\n",
      (unsigned long long)f.timestamp_ms,f.temperature_c,f.vibration_mm_s,f.rpm,f.pressure_bar,f.current_a,f.voltage_v,f.fuel_lph,f.flow_lpm,h.health_score,h.temp_alarm,h.vib_alarm,h.sensor_fault);
  }
  fprintf(stderr,"diag entries=%u last=%s\n",log.total, log.count?nau_log_get(&log,0):"(none)");
  return 0;
}
