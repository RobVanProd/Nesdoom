/* Minimal libretro frontend for Nestopia UE. Inputs are pad-only; RAM is read-only.
   Outputs actual core pixels and snapshots/trace. No host rendering of game objects. */
#include "libretro.h"
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <inttypes.h>
static unsigned pad,frame,fmt,nvid,fw,fh;static unsigned char *pixels;static int width=256,height=240;
static bool env(unsigned c,void *d){
 switch(c){
 case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT:fmt=*(enum retro_pixel_format*)d;return fmt==RETRO_PIXEL_FORMAT_XRGB8888||fmt==RETRO_PIXEL_FORMAT_RGB565||fmt==RETRO_PIXEL_FORMAT_0RGB1555;
 case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:*(const char**)d=".";return true;
 case RETRO_ENVIRONMENT_GET_VARIABLE:{struct retro_variable *v=d; v->value=NULL;return false;}
 case RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE:*(bool*)d=false;return true;
 case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION:*(unsigned*)d=0;return true;
 case RETRO_ENVIRONMENT_GET_OVERSCAN:*(bool*)d=true;return true;
 case RETRO_ENVIRONMENT_SET_VARIABLES:case RETRO_ENVIRONMENT_SET_SUPPORT_NO_GAME:case RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS:case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO:case RETRO_ENVIRONMENT_SET_GEOMETRY:case RETRO_ENVIRONMENT_SET_SYSTEM_AV_INFO:case RETRO_ENVIRONMENT_SET_SERIALIZATION_QUIRKS:return true;
 case RETRO_ENVIRONMENT_GET_CAN_DUPE:*(bool*)d=true;return true;
 default:return false;
 }}
static void vid(const void *p,unsigned w,unsigned h,size_t pitch){fw=w;fh=h;nvid++;if(!p)return;const int sw=w<width?w:width,sh=h<height?h:height;for(int y=0;y<sh;y++){const uint32_t *src=(const uint32_t*)((const char*)p+y*pitch);uint8_t *dst=pixels+((y+(height-sh)/2)*width+(width-sw)/2)*3;for(int x=0;x<sw;x++){if(fmt==RETRO_PIXEL_FORMAT_XRGB8888){uint32_t c=src[x];*dst++=c>>16;*dst++=c>>8;*dst++=c;}else{uint16_t c=((const uint16_t*)src)[x];int g=(fmt==RETRO_PIXEL_FORMAT_RGB565)?6:5;*dst++=((c>>(g+5))&31)*255/31;*dst++=((c>>5)&((1<<g)-1))*255/((1<<g)-1);*dst++=(c&31)*255/31;}}}}
static void au(int16_t l,int16_t r){}static size_t batch(const int16_t *d,size_t n){return n;}static void poll(void){}
static int16_t input(unsigned p,unsigned dev,unsigned i,unsigned id){if(p||dev!=RETRO_DEVICE_JOYPAD)return 0;switch(id){case RETRO_DEVICE_ID_JOYPAD_A:return !!(pad&128);case RETRO_DEVICE_ID_JOYPAD_B:return !!(pad&64);case RETRO_DEVICE_ID_JOYPAD_SELECT:return !!(pad&32);case RETRO_DEVICE_ID_JOYPAD_START:return !!(pad&16);case RETRO_DEVICE_ID_JOYPAD_UP:return !!(pad&8);case RETRO_DEVICE_ID_JOYPAD_DOWN:return !!(pad&4);case RETRO_DEVICE_ID_JOYPAD_LEFT:return !!(pad&2);case RETRO_DEVICE_ID_JOYPAD_RIGHT:return !!(pad&1);default:return 0;}}
static uint64_t hash(const unsigned char*p,int n){uint64_t h=14695981039346656037ULL;while(n--)h=(h^*p++)*1099511628211ULL;return h;}
static uint64_t wallhash(void){uint64_t h=14695981039346656037ULL;for(int y=40;y<140;y++)for(int x=0;x<256;x++){if(x>=96&&x<=159&&y>=94)continue;const uint8_t*p=pixels+3*(y*256+x);for(int j=0;j<3;j++)h=(h^p[j])*1099511628211ULL;}return h;}
static uint64_t scenehash(void){uint64_t h=14695981039346656037ULL;for(int y=40;y<168;y++)for(int x=0;x<256;x++){if(x>=96 && x<=159 && y>=94)continue;const uint8_t *p=pixels+3*(y*256+x);for(int j=0;j<3;j++)h=(h^p[j])*1099511628211ULL;}return h;}
/* Diagnostic pilot: follows a list of world-space cell-center waypoints.
   Reads pose/aim and supplies normal pad bits, emitting every pad byte.
   Replay mode does not use the pilot or know the route. */
static FILE *way,*rec;static int tx,ty,finished=0,have=0,was=0,lastsim=-1,usehold=0,spins=0,spinlast=-1;
static unsigned control(const unsigned char*m){
 if(frame<120)return 0;
 if(m[6]==0)return 16;
 if(m[6]==2){finished++;return 0;}
 if(m[6]==3)return 0;
 int x=m[10]*256+m[11],y=m[12]*256+m[13],yaw=m[14],sim=m[1]+256*m[0x49];
 if(spins>0){if(spinlast!=sim){if(spinlast!=-1)spins--;spinlast=sim;}if(spins>0)return 1;have=0;return 0;}
 if(!have){if(fscanf(way,"%d %d",&tx,&ty)!=2){int parked=getenv("PARK_YAW")!=NULL;int delta=((parked?atoi(getenv("PARK_YAW")):128)-m[14]+384)%256-128;if(parked&&delta==0){finished++;return 0;}return delta>0?1:delta<0?2:((frame/4)%2?64:0);}if(tx==-1){spins=ty;spinlast=-1;return 1;}have=1;}
 if(abs(tx-x)<=18&&abs(ty-y)<=18){have=0;return 0;}
 /* Use the larger residual first. When a waypoint is a cardinal corridor
    the small cross-axis error is at most one half movement quantum. */
 int dx=tx-x,dy=ty-y,t=(abs(dx)>abs(dy)?(dx>0?0:128):(dy>0?64:192));
 int turn=(t-yaw+384)%256-128;unsigned keys=0;
 if(turn>0)keys|=1;else if(turn<0)keys|=2;else keys|=8;
 if(m[0x42]!=255 && m[16]>0)keys|=128;
 if(sim!=lastsim){lastsim=sim;usehold^=1;}
 if(usehold&&!getenv("NO_USE"))keys|=64;
 return keys;
}
int main(int argc,char **argv){if(argc<5){fprintf(stderr,"rom pad.bin trace.csv raw.rgb|-|no\n");return 2;}FILE*f=fopen(argv[1],"rb");if(!f)return 3;fseek(f,0,SEEK_END);long n=ftell(f);rewind(f);void*rom=malloc(n);fread(rom,1,n,f);fclose(f);FILE*movie=fopen(argv[2],"rb");FILE*tr=fopen(argv[3],"w");FILE*rd=getenv("RAYDUMP")?fopen(getenv("RAYDUMP"),"wb"):NULL;FILE*od=getenv("OAMDUMP")?fopen(getenv("OAMDUMP"),"wb"):NULL;FILE*raw=!strcmp(argv[4],"no")?NULL:!strcmp(argv[4],"-")?stdout:fopen(argv[4],"wb");if(argc>=7){way=fopen(argv[5],"r");rec=fopen(argv[6],"wb");if(!way||!rec)return 8;}pixels=calloc(width*height,3);retro_set_environment(env);retro_set_video_refresh(vid);retro_set_audio_sample(au);retro_set_audio_sample_batch(batch);retro_set_input_poll(poll);retro_set_input_state(input);retro_init();struct retro_game_info game={argv[1],rom,n,NULL};if(!retro_load_game(&game)){fprintf(stderr,"load failed\n");return 4;}retro_set_controller_port_device(0,RETRO_DEVICE_JOYPAD);struct retro_system_av_info a;retro_get_system_av_info(&a);fprintf(stderr,"core NTSC=%d %.8f Hz output=%ux%u\n",retro_get_region()==RETRO_REGION_NTSC,a.timing.fps,a.geometry.base_width,a.geometry.base_height);const uint8_t *m=retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM);if(!m)return 5;fprintf(tr,"frame,pad,nmi,sim,pub,late,busy,mode,keys,x,y,yaw,hp,ammo,frags,doors,shots,blocks,rays,maxsteps,target,visible,full_hash,view_hash,ram_hash,scenery_hash,cached_rays,fallback_rays,dirty_cols,cache_hits,display_hash,ray_hash,wall_hash,vblank_overlap,reuse\n");int c;for(frame=0;(way?(frame<(getenv("MAX_FRAMES")?atoi(getenv("MAX_FRAMES")):30000)&&finished<90):(c=fgetc(movie))!=EOF);frame++){if(way){c=control(m);fputc(c,rec);}if(c==255){retro_reset();pad=0;}else pad=c;unsigned oldv=nvid;if(getenv("CYCLES"))fprintf(stderr,"HOSTFRAME %u\n",frame);retro_run();if(nvid!=oldv+1)return 6;if(raw)fwrite(pixels,1,width*height*3,raw);if(od){fwrite(m+0x200,1,256,od);fwrite(m+0x14,1,1,od);fwrite(m+0x687,1,1,od);}if(rd){fwrite(m+0x540,1,32,rd);fwrite(m+0x580,1,32,rd);fwrite(m+0x690,1,32,rd);fwrite(m+0x6b0,1,40,rd);fwrite(m+0x5e0,1,8,rd);}fprintf(tr,"%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%016"PRIx64",%016"PRIx64",%016"PRIx64",%016"PRIx64",%u,%u,%u,%u,%016"PRIx64",%016"PRIx64",%016"PRIx64",%u,%u\n",frame,pad,m[0]+256*m[0x48],m[1]+256*m[0x49],m[5]+256*m[0x4b],m[3],m[4],m[6],m[7],m[10]*256+m[11],m[12]*256+m[13],m[14],m[15],m[16],m[17],m[18],m[20],m[21],m[23],m[0x45],m[0x42],m[0x43],hash(pixels,width*height*3),hash(pixels+width*3*40,width*128*3),hash(m,2048),scenehash(),m[0xee],m[0xef],m[0x8e],m[0x8f],hash(m+0x300,512),hash(m+0x500,256),wallhash(),m[0x631]+256*m[0x632],m[0xf5]);}fprintf(stderr,"captured %u callbacks over %u frames (%ux%u)\n",nvid,frame,fw,fh);retro_unload_game();retro_deinit();fclose(tr);if(rec)fclose(rec);if(way)fclose(way);if(rd)fclose(rd);if(od)fclose(od);if(raw&&raw!=stdout)fclose(raw);return 0;}
