#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <time.h>
#include <math.h>
#include <sys/uio.h>
#include <sys/syscall.h>

/* External process_vm access only: no ptrace, remote thread or injected code.
 * Supports built-in profiles (global/cn) and dynamic auto:... layouts resolved from libssr.so. */
#define MAX_SCHEDULERS 256
#define MAX_NODE_BYTES 0x400
typedef uint64_t U;
typedef struct {
 const char *name,*package;
 U sig_off,director_off,sched_off,scene_off,scale_off,ts_off,tag_off,children_off,name_off;
 unsigned char sig[8];
} Profile;
static const Profile PROFILES[]={
 {"global","com.smilegate.chaoszero.stove.google",0x21d6a6c,0x3d45f70,0xd8,0x1d0,0x25c,0x38,0xe8,0x198,0x1d8,{0x00,0x5c,0x02,0xbd,0xc0,0x03,0x5f,0xd6}},
 {"cn","com.tencent.czn",0x2103f40,0x3c05128,0xd8,0x1c8,0x254,0x38,0xe8,0x198,0x1d8,{0x00,0x54,0x02,0xbd,0xc0,0x03,0x5f,0xd6}},
};
typedef struct { U p; float original,written; int valid; } Change;
static int game_pid=-1,game_watch=-1,active=0,ready=0,battle=0,coop=0,guard=0,guard_enabled=1,failed=0;
static U base,director,sched_off=0xd8,scene_off=0x1d0,scale_off=0x25c,ts_off=0x38,tag_off=0xe8,children_off=0x198,name_off=0x1d8;
static size_t node_bytes=0x1f0;
static float factor=1;
static Change changes[MAX_SCHEDULERS];
static volatile sig_atomic_t stopping=0;
static double heartbeat,scan_at;
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec/1e9;}
static void on_signal(int sig){(void)sig;stopping=1;}
static int alive(void){struct pollfd p={game_watch,POLLIN,0};return game_watch>=0&&poll(&p,1,0)==0;}
static int rd(U p,void *v,size_t n){
 struct iovec local={v,n},remote={(void *)(uintptr_t)p,n};
 return p>4096&&alive()&&process_vm_readv(game_pid,&local,1,&remote,1,0)==(ssize_t)n;
}
static int wr(U p,float f){
 struct iovec local={&f,4},remote={(void *)(uintptr_t)p,4};
 return alive()&&process_vm_writev(game_pid,&local,1,&remote,1,0)==4;
}
static U ptr(U p){U v=0;rd(p,&v,8);return v;}
static int eq(float a,float b){return isfinite(a)&&isfinite(b)&&fabsf(a-b)<0.0001f;}
static int schedulers(U *out){
 U v[2];if(!rd(director+sched_off,v,16)||v[1]<v[0]||(v[1]-v[0])%8)return -1;
 U n=(v[1]-v[0])/8;if(n<1||n>MAX_SCHEDULERS||!rd(v[0],out,n*8))return -1;return (int)n;
}
static void restore(void){
 U live[MAX_SCHEDULERS];int n=schedulers(live);
 if(n<0)return;
 for(int i=0;i<MAX_SCHEDULERS;i++)if(changes[i].valid){
  int seen=0;
  for(int j=0;j<n;j++)if(live[j]==changes[i].p){float f;seen=1;
   if(rd(live[j]+ts_off,&f,4)&&eq(f,changes[i].written)&&!wr(live[j]+ts_off,changes[i].original))failed=1;
  }
  if(seen)changes[i].valid=0;
 }
}
static int visited,hand,hud;
static void walk(U p,int depth,int in_select){
 if(!p||depth>7||++visited>2400)return;
 unsigned char node[MAX_NODE_BYTES];if(!rd(p,node,node_bytes))return;
 char name[101]={0};unsigned char *s=node+name_off;
 if(!(s[0]&1)){size_t n=s[0]>>1;if(n<=22)memcpy(name,s+1,n);}
 else {U len,buf;memcpy(&len,s+8,8);memcpy(&buf,s+16,8);if(len<=100)rd(buf,name,len);}
 if(in_select&&name[0])guard=1;
 if(!strcmp(name,"__10_Contents")){ready=1;return;}
 if(!strcmp(name,"wnd/game_hud_hand"))hand=1;
 if(!strcmp(name,"wnd/game_hud_bottom"))hud=1;
 if(!strncmp(name,"wnd/",4)&&strstr(name,"multiplay"))coop=1;
 if(!strcmp(name,"rhythm_game")||!strcmp(name,"tycoon_rooty")||(!strncmp(name,"wnd/",4)&&(strstr(name,"card_select")||strstr(name,"select_card")||strstr(name,"spark")||strstr(name,"rhythm_game")||strstr(name,"tycoon_rooty"))))guard=1;
 if(!strcmp(name,"__390_Cache")||!strcmp(name,"_Preload"))return;
 int child_select=in_select||!strcmp(name,"__123_HandCardSelectUI")||!strcmp(name,"__167_CardSelectDetail")||!strcmp(name,"__166_StorySelect")||!strcmp(name,"r_spark_root");
 U a,b;memcpy(&a,node+children_off,8);memcpy(&b,node+children_off+8,8);
 if(b<a||(b-a)%8||(b-a)/8>1000)return;
 U children[1000];size_t count=(b-a)/8;
 if(count&&!rd(a,children,count*8))return;
 for(size_t i=0;i<count;i++)walk(children[i],depth+1,child_select);
}
static void tick(void){
 if(!alive()){failed=1;stopping=1;return;}
 U live[MAX_SCHEDULERS];int n=schedulers(live);
 if(n<0){failed=1;factor=1;restore();return;}
 double scan_iv=(active&&factor>1.0f)?.025:.25;
 if(now()-scan_at>scan_iv){visited=hand=hud=ready=coop=guard=0;walk(ptr(director+scene_off),0,0);battle=hand&&hud;scan_at=now();}
 if(!active||!ready||coop||(guard_enabled&&guard)||factor==1||now()-heartbeat>2.5||failed){restore();return;}
 for(int j=0;j<n;j++){
  float current;int tag;if(!rd(live[j]+ts_off,&current,4)||!rd(live[j]+tag_off,&tag,4)){failed=1;break;}
  int slot=-1;for(int i=0;i<MAX_SCHEDULERS;i++)if(changes[i].valid&&changes[i].p==live[j])slot=i;
  float original=slot>=0&&eq(current,changes[slot].written)?changes[slot].original:current;
  if(tag!=-1||!isfinite(original)||original<=0||original>4){
   if(slot>=0){if(eq(current,changes[slot].written))wr(live[j]+ts_off,changes[slot].original);changes[slot].valid=0;}
   continue;
  }
  if(slot<0)for(int i=0;i<MAX_SCHEDULERS;i++)if(!changes[i].valid){slot=i;break;}
  if(slot<0){
   for(int i=0;i<MAX_SCHEDULERS;i++){
    int in_live=0;for(int k=0;k<n;k++)if(live[k]==changes[i].p){in_live=1;break;}
    if(!in_live){slot=i;break;}
   }
  }
  if(slot<0){failed=1;break;}
  changes[slot]=(Change){live[j],original,original*factor,1};
  if(!eq(current,changes[slot].written)&&!wr(live[j]+ts_off,changes[slot].written)){failed=1;break;}
 }
 if(failed){factor=1;restore();}
}
static void status(void){
 int count=0;for(int i=0;i<MAX_SCHEDULERS;i++)count+=changes[i].valid;
 float ds=0;rd(director+scale_off,&ds,4);
 printf("{\"factor\":%.6g,\"battle\":%s,\"contentReady\":%s,\"foreground\":%s,\"coop\":%s,\"guard\":%s,\"guardEnabled\":%s,\"error\":\"%s\",\"modified\":%d,\"directorScale\":%.6g,\"helper_pid\":%d,\"schedulers\":[",factor,battle?"true":"false",ready?"true":"false",active?"true":"false",coop?"true":"false",guard?"true":"false",guard_enabled?"true":"false",failed?"memory access failed":"",count,ds,getpid());
 U live[MAX_SCHEDULERS];int n=schedulers(live);
 for(int j=0;j<n;j++){float f=0,orig=0;int tag=0;rd(live[j]+ts_off,&f,4);rd(live[j]+tag_off,&tag,4);orig=f;
  for(int i=0;i<MAX_SCHEDULERS;i++)if(changes[i].valid&&changes[i].p==live[j])orig=changes[i].original;
  printf("%s{\"address\":\"0x%llx\",\"tag\":%d,\"scale\":%.6g,\"base\":%.6g}",j?",":"",(unsigned long long)live[j],tag,f,orig);
 }
 puts("]}");fflush(stdout);
}
static int anim_count,anim_visited;
static void animations(U p,int depth){
 if(!p||depth>40||++anim_visited>10000||anim_count>=128)return;
 unsigned char node[MAX_NODE_BYTES];if(!rd(p,node,node_bytes))return;
 char name[101]={0},type[100]={0};unsigned char *s=node+name_off;
 if(!(s[0]&1)){size_t n=s[0]>>1;if(n<=22)memcpy(name,s+1,n);}
 else {U len,buf;memcpy(&len,s+8,8);memcpy(&buf,s+16,8);if(len<=100)rd(buf,name,len);}
 if(!strcmp(name,"__390_Cache"))return;
 if(!strncmp(name,"model/",6)){
  U vt;memcpy(&vt,node,8);U ti=ptr(vt-8);rd(ptr(ti+8),type,sizeof type-1);
  U state=0;int offset=0;
  if(strstr(type,"v317SkeletonAnimation")){state=ptr(p+0x578);offset=0x70;}
  if(strstr(type,"v417SkeletonAnimation")){state=ptr(p+0x570);offset=0x7c;}
  if(state&&ptr(state+0x58)>0){U track=ptr(ptr(state+0x68));float t;
   if(track&&rd(track+offset,&t,4)&&isfinite(t)){
    /* Names are omitted so arbitrary resource text never enters JSON. */
    printf("%s{\"node\":\"0x%llx\",\"track\":\"0x%llx\",\"time\":%.9g}",anim_count?",":"",(unsigned long long)p,(unsigned long long)track,t);anim_count++;
   }
  }
 }
 U a,b;memcpy(&a,node+children_off,8);memcpy(&b,node+children_off+8,8);
 if(b<a||(b-a)%8||(b-a)/8>1000)return;
 U children[1000];size_t count=(b-a)/8;if(count&&!rd(a,children,count*8))return;
 for(size_t i=0;i<count;i++)animations(children[i],depth+1);
}
static int hex_byte(const char *s,unsigned char *out){
 unsigned v=0;
 for(int i=0;i<2;i++){
  char c=s[i];unsigned d;
  if(c>='0'&&c<='9')d=(unsigned)(c-'0');
  else if(c>='a'&&c<='f')d=(unsigned)(c-'a'+10);
  else if(c>='A'&&c<='F')d=(unsigned)(c-'A'+10);
  else return 0;
  v=(v<<4)|d;
 }
 *out=(unsigned char)v;return 1;
}
static int parse_auto_profile(const char *spec,Profile *out,char *pkg_buf,size_t pkg_cap){
 char copy[256];if(strlen(spec)>=sizeof copy)return 0;
 strcpy(copy,spec);
 char *tok[12];int n=0;
 for(char *p=copy;*p&&n<12;){
  tok[n++]=p;
  char *colon=strchr(p,':');
  if(!colon)break;
  *colon=0;p=colon+1;
 }
 if(n!=12||strcmp(tok[0],"auto")||strlen(tok[1])>=pkg_cap||strlen(tok[3])!=16)return 0;
 strcpy(pkg_buf,tok[1]);
 out->name="auto";out->package=pkg_buf;
 out->sig_off=strtoull(tok[2],NULL,16);
 for(int i=0;i<8;i++)if(!hex_byte(tok[3]+i*2,&out->sig[i]))return 0;
 out->director_off=strtoull(tok[4],NULL,16);
 out->sched_off=strtoull(tok[5],NULL,16);
 out->scene_off=strtoull(tok[6],NULL,16);
 out->scale_off=strtoull(tok[7],NULL,16);
 out->ts_off=strtoull(tok[8],NULL,16);
 out->tag_off=strtoull(tok[9],NULL,16);
 out->children_off=strtoull(tok[10],NULL,16);
 out->name_off=strtoull(tok[11],NULL,16);
 return out->director_off&&out->children_off+16<=MAX_NODE_BYTES&&out->name_off+24<=MAX_NODE_BYTES;
}
int main(int argc,char **argv){
 if(argc<3||argc>4)return 2;
 const char *prof_arg=argc==4?argv[3]:"global";
 Profile dyn;char pkg_buf[128]={0};const Profile *prof=NULL;
 if(!strncmp(prof_arg,"auto:",5)){
  if(parse_auto_profile(prof_arg,&dyn,pkg_buf,sizeof pkg_buf))prof=&dyn;
 }else{
  for(size_t i=0;i<sizeof PROFILES/sizeof PROFILES[0];i++)if(!strcmp(PROFILES[i].name,prof_arg))prof=&PROFILES[i];
 }
 if(!prof)return 2;
 sched_off=prof->sched_off;scene_off=prof->scene_off;scale_off=prof->scale_off;
 ts_off=prof->ts_off;tag_off=prof->tag_off;children_off=prof->children_off;name_off=prof->name_off;
 size_t need_c=(size_t)children_off+16,need_n=(size_t)name_off+24;
 node_bytes=need_c>need_n?need_c:need_n;
 if(node_bytes>MAX_NODE_BYTES)return 2;
 int pid=atoi(argv[1]);base=strtoull(argv[2],NULL,16);char path[128],cmd[128]={0};
 snprintf(path,sizeof path,"/proc/%d/cmdline",pid);int fd=open(path,O_RDONLY);
 if(fd<0||read(fd,cmd,sizeof cmd-1)<=0)return 3;close(fd);
 if(strcmp(cmd,prof->package))return 4;
 game_pid=pid;game_watch=(int)syscall(SYS_pidfd_open,pid,0);
 if(game_watch<0){perror("watch game process");return 5;}
 unsigned char signature[8];
 if(!rd(base+prof->sig_off,signature,8)||memcmp(signature,prof->sig,8))return 6;
 director=ptr(base+prof->director_off);U live[MAX_SCHEDULERS];if(!director||schedulers(live)<0)return 7;
 signal(SIGTERM,on_signal);signal(SIGINT,on_signal);signal(SIGHUP,on_signal);signal(SIGPIPE,SIG_IGN);
 heartbeat=now();tick();status();
 char input[128];size_t used=0;
 while(!stopping){
  struct pollfd p={STDIN_FILENO,POLLIN,0};int rc=poll(&p,1,(active&&factor>1.0f)?20:100);
  if(rc>0&&(p.revents&(POLLIN|POLLHUP))){
   char c;ssize_t got=read(0,&c,1);if(got<=0)break;
   if(c=='\n'){
    input[used]=0;used=0;
    if(input[0]=='H'){active=atoi(input+1)!=0;heartbeat=now();}
    else if(input[0]=='F'){float f=strtof(input+1,NULL);if(isfinite(f)&&f>=1.0f&&f<=10.0f){restore();factor=f;}else failed=1;}
    else if(input[0]=='G'){guard_enabled=atoi(input+1)!=0;}
    else if(input[0]=='Q'){factor=1;restore();status();break;}
    else if(input[0]=='A'){tick();anim_count=anim_visited=0;printf("{\"animations\":[");animations(ptr(director+scene_off),0);puts("]}");fflush(stdout);continue;}
    else if(input[0]!='S'){failed=1;}
    tick();status();
   }else if(used<sizeof input-1)input[used++]=c;else {failed=1;stopping=1;}
  }
  tick();
 }
 restore();close(game_watch);return failed?8:0;
}
