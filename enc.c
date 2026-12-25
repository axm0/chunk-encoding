// FIRSTP=1 makes the first frame of every batch a P-frame.
// enc in.yuv w h preset crf params first batch out.h264 : prints frames, largest number held after a batch, CPU seconds (user plus system)
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <x264.h>
int main(int c,char**v){ int w=atoi(v[2]),h=atoi(v[3]),first=atoi(v[7]),n=atoi(v[8]); int firstp=getenv("FIRSTP")!=0; FILE*f=fopen(v[1],"rb"),*o=fopen(v[9],"wb"); x264_param_t p; x264_param_default_preset(&p,v[4],0);
 p.i_width=w;p.i_height=h;p.i_csp=X264_CSP_I420;p.i_fps_num=16;p.i_fps_den=1;p.i_timebase_num=1;p.i_timebase_den=16;p.b_vfr_input=0;p.i_threads=1;p.i_sync_lookahead=0;p.b_annexb=1;p.b_repeat_headers=1;p.i_log_level=getenv("DBG")?X264_LOG_DEBUG:X264_LOG_WARNING;p.rc.i_rc_method=X264_RC_CRF;p.rc.f_rf_constant=atof(v[5]);
 char*q=strdup(v[6]); for(char*t=strtok(q,":");t;t=strtok(0,":")){char*e=strchr(t,'=');if(e)*e++=0;if(x264_param_parse(&p,t,e)){fprintf(stderr,"bad %s\n",t);return 1;}}
 p.i_threads=1; p.i_sync_lookahead=0; x264_t*x=x264_encoder_open(&p); size_t sz=w*h*3/2; int N=0,got=0,late=0; uint8_t*all=0; size_t cap=0,len=0; while(1){ if(len+sz>cap){cap=(cap?cap*2:sz*96);all=realloc(all,cap);} if(fread(all+len,1,sz,f)!=sz)break; len+=sz;N++; }
 struct rusage a,b; getrusage(RUSAGE_SELF,&a); x264_nal_t*nal; int k; x264_picture_t in,out;
 #define PUT(P) {int r=x264_encoder_encode(x,&nal,&k,P,&out); if(r<0)return 2; if(r){fwrite(nal[0].p_payload,1,r,o);got++;}}
 for(int i=0;i<N;i++){ x264_picture_init(&in); in.i_pts=i; if(firstp&&n&&i>=first&&(i-first)%n==0)in.i_type=X264_TYPE_P; in.img.i_csp=X264_CSP_I420; in.img.i_plane=3; uint8_t*y=all+i*sz; in.img.plane[0]=y;in.img.plane[1]=y+w*h;in.img.plane[2]=y+w*h*5/4;in.img.i_stride[0]=w;in.img.i_stride[1]=in.img.i_stride[2]=w/2; PUT(&in);
  if(n&&i+1>=first&&(i+1-first)%n==0){ while(x264_encoder_delayed_frames(x))PUT(0); if(i+1-got>late)late=i+1-got; } }
 while(x264_encoder_delayed_frames(x))PUT(0); getrusage(RUSAGE_SELF,&b); fclose(o); x264_encoder_close(x);
 printf("%d %d %d %.4f\n",N,got,late,(b.ru_utime.tv_sec-a.ru_utime.tv_sec)+(b.ru_utime.tv_usec-a.ru_utime.tv_usec)/1e6+(b.ru_stime.tv_sec-a.ru_stime.tv_sec)+(b.ru_stime.tv_usec-a.ru_stime.tv_usec)/1e6); }
