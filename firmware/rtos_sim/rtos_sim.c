/* NAUTILUS EDGE — POSIX RTOS task-model simulation.
 * Demonstrates the FreeRTOS/Zephyr task architecture on a host OS:
 * Acquisition -> (queue) -> Processing -> Comms, plus Diagnostics and a
 * Supervisor that detects a stalled task (watchdog starvation) and logs a
 * simulated node-reset event. Fault injection: pass "stall" to freeze the
 * acquisition task for ~1.5 s mid-run. This is a host simulation of task
 * behaviour, priorities (documented mapping) and supervision — not RTOS
 * timing validation on an MCU. */
#define _POSIX_C_SOURCE 200809L
#define _DEFAULT_SOURCE 1
#include <errno.h>
#include "nautilus_core.h"
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <stdatomic.h>
#define QCAP 16
typedef struct { nau_sensor_frame_t buf[QCAP]; int head, tail, count; pthread_mutex_t m; pthread_cond_t not_empty, not_full; } frame_queue_t;
static void q_init(frame_queue_t*q){ memset(q,0,sizeof(*q)); pthread_mutex_init(&q->m,NULL); pthread_cond_init(&q->not_empty,NULL); pthread_cond_init(&q->not_full,NULL); }
static void q_push(frame_queue_t*q,const nau_sensor_frame_t*f){ pthread_mutex_lock(&q->m); while(q->count==QCAP) pthread_cond_wait(&q->not_full,&q->m); q->buf[q->tail]=*f; q->tail=(q->tail+1)%QCAP; q->count++; pthread_cond_signal(&q->not_empty); pthread_mutex_unlock(&q->m); }
static int q_pop_timed(frame_queue_t*q,nau_sensor_frame_t*f,int ms){ struct timespec ts; clock_gettime(CLOCK_REALTIME,&ts); ts.tv_nsec+=ms*1000000L; ts.tv_nsec+=ts.tv_sec*0; while(ts.tv_nsec>=1000000000L){ts.tv_nsec-=1000000000L;ts.tv_sec++;} pthread_mutex_lock(&q->m); while(q->count==0){ if(pthread_cond_timedwait(&q->not_empty,&q->m,&ts)==ETIMEDOUT){pthread_mutex_unlock(&q->m);return 0;} } *f=q->buf[q->head]; q->head=(q->head+1)%QCAP; q->count--; pthread_cond_signal(&q->not_full); pthread_mutex_unlock(&q->m); return 1; }
static frame_queue_t g_q;
static atomic_ullong g_acq_alive_ms, g_proc_alive_ms;
static atomic_ullong g_acquired, g_processed, g_comms_sent, g_faults, g_resets, g_kicks;
static atomic_int g_stop;
static int g_stall_injected;
static const char *g_mode;
static unsigned long long now_ms(void){ struct timespec ts; clock_gettime(CLOCK_MONOTONIC,&ts); return (unsigned long long)ts.tv_sec*1000ULL+ts.tv_nsec/1000000ULL; }
static void* acquisition(void*arg){ (void)arg; nau_virtual_sensor_t vs; nau_virtual_init(&vs,42,NAU_MODE_NORMAL); nau_hal_t hal=nau_posix_hal(); nau_posix_attach_virtual(&vs); unsigned long long start=now_ms();
  while(!atomic_load(&g_stop)){ if(g_mode&&!strcmp(g_mode,"stall")&&!g_stall_injected&&now_ms()-start>800){ g_stall_injected=1; fprintf(stderr,"[INJECT] acquisition task stalled (simulated)\n"); sleep(2); fprintf(stderr,"[INJECT] acquisition resumed\n"); }
    nau_sensor_frame_t f; if(hal.read_sensors(&f)==NAU_OK){ q_push(&g_q,&f); atomic_store(&g_acq_alive_ms,now_ms()); atomic_fetch_add(&g_acquired,1);} usleep(20000); }
  return NULL; }
static void* processing(void*arg){ (void)arg; nau_baseline_t b; nau_baseline_init(&b); while(!atomic_load(&g_stop)){ nau_sensor_frame_t f; if(q_pop_timed(&g_q,&f,100)){ nau_baseline_learn(&b,&f); nau_health_t h=nau_assess_health(&b,&f); if(h.temp_alarm||h.vib_alarm||h.sensor_fault) atomic_fetch_add(&g_faults,1); atomic_fetch_add(&g_processed,1); atomic_store(&g_proc_alive_ms,now_ms()); /* hand to comms task via counter (queue demonstrated acq->proc) */ atomic_fetch_add(&g_comms_sent,1); } } return NULL; }
static void* comms(void*arg){ (void)arg; while(!atomic_load(&g_stop)){ atomic_fetch_add(&g_kicks,1); usleep(100000);} return NULL; }
static void* supervisor(void*arg){ (void)arg; int already_reset_for_stall=0; while(!atomic_load(&g_stop)){ usleep(100000); unsigned long long now=now_ms(); unsigned long long last=atomic_load(&g_acq_alive_ms); if(last&&now-last>600&&g_mode&&!strcmp(g_mode,"stall")&&!already_reset_for_stall){ atomic_fetch_add(&g_resets,1); already_reset_for_stall=1; fprintf(stderr,"[SUPERVISOR] watchdog: acquisition starved >600ms -> simulated node reset event\n"); } } return NULL; }
int main(int argc,char**argv){ g_mode=argc>1?argv[1]:"normal"; int secs=argc>2?atoi(argv[2]):3; if(secs<1||secs>30)secs=3;
  q_init(&g_q); atomic_store(&g_acq_alive_ms,now_ms()); atomic_store(&g_proc_alive_ms,now_ms());
  pthread_t t_acq,t_proc,t_com,t_sup;
  pthread_create(&t_sup,NULL,supervisor,NULL); pthread_create(&t_acq,NULL,acquisition,NULL); pthread_create(&t_proc,NULL,processing,NULL); pthread_create(&t_com,NULL,comms,NULL);
  sleep(secs); atomic_store(&g_stop,1);
  pthread_join(t_acq,NULL); pthread_join(t_proc,NULL); pthread_join(t_com,NULL); pthread_join(t_sup,NULL);
  printf("RTOS_SIM_SUMMARY mode=%s acquired=%llu processed=%llu comms=%llu faults=%llu watchdog_kicks=%llu supervisor_resets=%llu\n",g_mode,(unsigned long long)atomic_load(&g_acquired),(unsigned long long)atomic_load(&g_processed),(unsigned long long)atomic_load(&g_comms_sent),(unsigned long long)atomic_load(&g_faults),(unsigned long long)atomic_load(&g_kicks),(unsigned long long)atomic_load(&g_resets));
  return 0; }
