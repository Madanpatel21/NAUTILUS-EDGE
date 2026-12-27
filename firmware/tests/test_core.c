#include "nautilus_core.h"
#include <stdio.h>
#include <string.h>
#include <math.h>
static int fails=0,total=0;
#define CHECK(c) do{ total++; if(!(c)){ printf("FAIL %s:%d %s\n",__FILE__,__LINE__,#c); fails++; } }while(0)
int main(void){
  nau_virtual_sensor_t s; nau_sensor_frame_t f;
  nau_virtual_init(&s,42,NAU_MODE_NORMAL); nau_virtual_step(&s,&f);
  CHECK(f.sensor_online==1); CHECK(f.temperature_c>40 && f.temperature_c<115); CHECK(f.vibration_mm_s>0 && f.vibration_mm_s<10); CHECK(f.rpm>1000);
  /* determinism */
  nau_virtual_sensor_t a,b; nau_sensor_frame_t fa,fb; nau_virtual_init(&a,7,NAU_MODE_NORMAL); nau_virtual_init(&b,7,NAU_MODE_NORMAL);
  nau_virtual_step(&a,&fa); nau_virtual_step(&b,&fb); CHECK(fa.temperature_c==fb.temperature_c && fa.rpm==fb.rpm);
  /* moving average settles */
  nau_moving_avg_t ma; nau_ma_init(&ma); float v=0; for(int i=0;i<20;i++) v=nau_ma_push(&ma,10.0f); CHECK(fabsf(v-10.0f)<1e-4);
  /* median */
  float arr[]={1,9,2,8,3}; CHECK(fabsf(nau_median(arr,5)-3.0f)<1e-4);
  /* disconnect fault injection */
  nau_virtual_init(&s,1,NAU_MODE_DISCONNECTED); nau_virtual_step(&s,&f); CHECK(f.sensor_online==0);
  nau_baseline_t base; nau_baseline_init(&base); nau_health_t h=nau_assess_health(&base,&f); CHECK(h.sensor_fault==1 && h.health_score==0);
  /* fault mode drives alarms eventually */
  nau_virtual_init(&s,99,NAU_MODE_FAULT); int alarmed=0; for(int i=0;i<400;i++){ nau_virtual_step(&s,&f); h=nau_assess_health(&base,&f); if(h.temp_alarm||h.vib_alarm) alarmed=1; } CHECK(alarmed==1); CHECK(f.temperature_c>95.0f);
  /* log ring */
  nau_diag_log_t log; nau_log_init(&log); nau_log_add(&log,"hello"); CHECK(strcmp(nau_log_get(&log,0),"hello")==0);
  /* zscore guard */
  CHECK(nau_zscore(10,0,99)==0);
  printf("%d/%d checks passed\n", total-fails,total);
  return fails?1:0;
}
