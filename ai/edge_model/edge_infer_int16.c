/* Int16-threshold quantized forest inference. Same scheme as edge_infer_int8.c
 * but thresholds/probs use 16-bit code space (probs still p_q/255 in a uint8 field).
 * stdin mode: 8 comma floats -> "prob,class". --bench N: host timing. */
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <math.h>
#include "edge_forest_int16.h"
static void quantize_input16(const float*x, uint16_t*q){
  for(int j=0;j<8;j++){ long r=lrintf((x[j]-nau_q_min[j])/nau_q_scale[j]); if(r<0)r=0; if(r>NAU_Q16_LEVELS)r=NAU_Q16_LEVELS; q[j]=(uint16_t)r; }
}
static float tree_predict_q16(const nau_q16_tree_t*t,const uint16_t*x){
  int i=0; while(t->nodes[i].feature>=0){ i = (x[t->nodes[i].feature] <= t->nodes[i].threshold) ? t->nodes[i].left : t->nodes[i].right; }
  return t->nodes[i].p_anomaly_q/255.0f;
}
float nau_forest_q16_predict(const float*x){ uint16_t q[8]; quantize_input16(x,q); float s=0; for(int i=0;i<NAU_Q16_FOREST_COUNT;i++) s+=tree_predict_q16(&nau_forest_q16[i],q); return s/NAU_Q16_FOREST_COUNT; }
int main(int argc,char**argv){
  if(argc>1 && !strcmp(argv[1],"--bench")){
    int n=argc>2?atoi(argv[2]):100000; uint32_t s=12345; double acc=0;
    struct timespec a,b; clock_gettime(CLOCK_MONOTONIC,&a);
    for(int i=0;i<n;i++){ float x[8]; for(int j=0;j<8;j++){ s=s*1664525u+1013904223u; x[j]=(s>>8)/16777216.0f*100.0f; } acc+=nau_forest_q16_predict(x); }
    clock_gettime(CLOCK_MONOTONIC,&b);
    double ms=(b.tv_sec-a.tv_sec)*1000.0+(b.tv_nsec-a.tv_nsec)/1e6;
    printf("BENCH n=%d total_ms=%.3f us_per_sample=%.3f acc=%.1f\n",n,ms,ms*1000.0/n,acc); return 0;
  }
  char line[512];
  while(fgets(line,sizeof(line),stdin)){ float x[8]; int k=0; char*save=NULL; char*tok=strtok_r(line,", \t\r\n",&save); while(tok&&k<8){ x[k++]=strtof(tok,NULL); tok=strtok_r(NULL,", \t\r\n",&save);} if(k==8){ float p=nau_forest_q16_predict(x); printf("%.6f,%d\n",p,p>=0.5f?1:0);} }
  return 0;
}
