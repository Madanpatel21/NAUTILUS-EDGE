#include "nautilus_core.h"
#include <string.h>
#include <stdio.h>
#include <math.h>
#include <stdlib.h>
static uint32_t rng_next(uint32_t *s){ uint32_t x=*s; if(!x) x=2463534242u; x^=x<<13; x^=x>>17; x^=x<<5; *s=x; return x; }
static float frand(uint32_t *s){ return (rng_next(s)%100000)/100000.0f; } /* [0,1) deterministic for tests */
void nau_virtual_init(nau_virtual_sensor_t *s,uint32_t seed,nau_mode_t mode){ memset(s,0,sizeof(*s)); s->rng=seed?seed:1; s->mode=mode; s->rpm_cmd=1450.0f; }
void nau_virtual_set_rpm(nau_virtual_sensor_t *s,float rpm){ s->rpm_cmd=rpm; }
void nau_virtual_step(nau_virtual_sensor_t *s,nau_sensor_frame_t *o){
  memset(o,0,sizeof(*o)); s->tick++;
  float load = s->rpm_cmd/1800.0f; if(load>1.2f) load=1.2f; if(load<0) load=0;
  if(s->mode==NAU_MODE_DEGRADING) s->degradation += 0.0008f; /* slow wear */
  if(s->mode==NAU_MODE_FAULT) s->degradation += 0.01f;
  if(s->degradation>1.0f) s->degradation=1.0f;
  float d=s->degradation;
  float n1=frand(&s->rng)-0.5f, n2=frand(&s->rng)-0.5f, n3=frand(&s->rng)-0.5f;
  o->timestamp_ms = s->tick*1000ULL;
  o->sensor_online = (s->mode!=NAU_MODE_DISCONNECTED);
  o->rpm = s->rpm_cmd + n1*12.0f;
  o->temperature_c = 62.0f + load*28.0f + d*38.0f + n2*1.4f;         /* 62..~128 pinned faulty */
  o->vibration_mm_s = 1.1f + load*1.6f + d*d*11.0f + (frand(&s->rng)*0.35f);
  o->pressure_bar = 6.5f - load*1.2f - d*2.0f + n3*0.15f;
  o->current_a = 8.0f + load*42.0f + d*18.0f + n1*1.2f;
  o->voltage_v = 24.0f - load*1.8f - d*2.5f + n2*0.2f;
  o->fuel_lph = 2.0f + load*load*22.0f + d*6.0f + n3*0.4f;
  o->flow_lpm = 40.0f + load*80.0f - d*15.0f + n2*2.0f;
  o->operating_hours = 12480u + (uint32_t)(s->tick/3600u);
  if(!o->sensor_online){ /* disconnected: NaN-like sentinel handled by caller via sensor_online=0 */ o->temperature_c=-999.0f; o->vibration_mm_s=-999.0f; }
}
void nau_ma_init(nau_moving_avg_t *f){ memset(f,0,sizeof(*f)); }
float nau_ma_push(nau_moving_avg_t *f,float v){ if(f->count<NAU_FILTER_WINDOW){f->buf[f->idx]=v;f->sum+=v;f->count++;} else {f->sum+=v-f->buf[f->idx];f->buf[f->idx]=v;} f->idx=(f->idx+1)%NAU_FILTER_WINDOW; return f->count?f->sum/f->count:0; }
static int cmpf(const void *a,const void *b){ float x=*(const float*)a,y=*(const float*)b; return (x>y)-(x<y); }
float nau_median(const float *v,size_t n){ if(!n) return 0; float tmp[64]; if(n>64) n=64; memcpy(tmp,v,n*sizeof(float)); qsort(tmp,n,sizeof(float),cmpf); return n%2?tmp[n/2]:(tmp[n/2-1]+tmp[n/2])/2.0f; }
void nau_baseline_init(nau_baseline_t *b){ memset(b,0,sizeof(*b)); b->temp_mean=78; b->temp_std=4; b->vib_mean=2.2f; b->vib_std=0.6f; }
static void welford(float *mean,float *m2,uint32_t n,float x){ float d=x-*mean; *mean+=d/(float)n; float d2=x-*mean; *m2+=d*d2; }
#include <math.h>
void nau_baseline_learn(nau_baseline_t *b,const nau_sensor_frame_t *f){ if(!f->sensor_online) return; if(b->n>=200) return; /* freeze after commissioning window so faults cannot be learned as normal */ b->n++; /* exponential-ish Welford via stored variance approximation */ float nt=(float)b->n; float dt=f->temperature_c-b->temp_mean; b->temp_mean+=dt/nt; float dv=f->vibration_mm_s-b->vib_mean; b->vib_mean+=dv/nt; if(b->n>2){ b->temp_std=sqrtf(b->temp_std*b->temp_std*0.98f + dt*dt*0.02f)+0.01f; b->vib_std=sqrtf(b->vib_std*b->vib_std*0.98f + dv*dv*0.02f)+0.01f; } (void)welford; }
float nau_zscore(float mean,float stdv,float x){ if(stdv<=1e-6f) return 0; return fabsf(x-mean)/stdv; }
nau_health_t nau_assess_health(const nau_baseline_t *b,const nau_sensor_frame_t *f){
  nau_health_t h; memset(&h,0,sizeof(h));
  if(!f->sensor_online){ h.sensor_fault=1; h.health_score=0; return h; }
  float zt=nau_zscore(b->temp_mean,b->temp_std,f->temperature_c);
  float zv=nau_zscore(b->vib_mean,b->vib_std,f->vibration_mm_s);
  h.temp_alarm = (f->temperature_c>95.0f || zt>3.0f);
  h.vib_alarm  = (f->vibration_mm_s>7.1f || zv>3.0f); /* ISO 10816-3 zone C boundary ~7.1 mm/s */
  float penalty = zt*6.0f + zv*8.0f;
  if(f->temperature_c>95) penalty += 18;
  if(f->vibration_mm_s>7.1f) penalty += 22;
  h.health_score = 100.0f - penalty; if(h.health_score<0) h.health_score=0; if(h.health_score>100) h.health_score=100;
  h.wear_rate_per_hour = (zt+zv)*0.02f;
  return h;
}
void nau_log_init(nau_diag_log_t *l){ memset(l,0,sizeof(*l)); }
void nau_log_add(nau_diag_log_t *l,const char *msg){ snprintf(l->lines[l->head],96,"%s",msg?msg:""); l->head=(l->head+1)%NAU_LOG_CAP; if(l->count<NAU_LOG_CAP) l->count++; l->total++; }
const char* nau_log_get(const nau_diag_log_t *l,uint8_t i){ if(i>=l->count) return ""; int idx=(int)l->head-1-(int)i; idx=((idx%NAU_LOG_CAP)+NAU_LOG_CAP)%NAU_LOG_CAP; return l->lines[idx]; }
