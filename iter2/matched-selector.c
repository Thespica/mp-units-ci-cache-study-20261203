#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <string.h>
#include <limits.h>
#include <fcntl.h>
#include <sys/file.h>
#include <stdint.h>
static char* relative_arg(const char *a, const char *base, const char *cwd) {
  size_t n=strlen(base); const char *p=a; size_t flag=0;
  if (!strncmp(a,"-I/",3)) {flag=2;p+=2;}
  else if (a[0]!='/') return (char *)a;
  if(strncmp(p,base,n)||(p[n]&&p[n]!='/')) return (char *)a;
  char *ret=calloc(1,strlen(a)+strlen(cwd)+24);
  if (!ret) exit(126);
  memcpy(ret,a,flag);
  for(const char *s=cwd+n;*s;s++) if(*s=='/') strcat(ret,"../");
  if(p[n]) strcat(ret,p+n+1);
  size_t m=strlen(ret);if(m>0&&ret[m-1]=='/') ret[m-1]=0;
  if(strlen(ret)==flag) strcat(ret,".");
  return ret;
}
int main(int argc,char **argv) {
  const char *backend=getenv("STUDY_CCACHE"),*base=getenv("CCACHE_BASEDIR"),*policy=getenv("STUDY_POLICY"),*list=getenv("STUDY_MASK");
  char cwd[PATH_MAX],marker[PATH_MAX];const char *out=NULL;int compile=0;
  if(argc>=2 && !strcmp(argv[1],"gcc") && base && list && policy && getcwd(cwd,sizeof(cwd))) {
    for(int i=2;i<argc;i++){if(!strcmp(argv[i],"-c")) compile=1;if(!strcmp(argv[i],"-o") && i+1<argc) out=argv[i+1];}
    const char *leaf=strrchr(cwd,'/');
    int matched_mode = getenv("STUDY_MATCHED") != NULL;
    if(matched_mode && compile && !out) for(int j=2;j<argc;j++) if(!strcmp(argv[j],"conftest.c")) out="conftest.o";
    int random_pick=0;
    if(matched_mode && compile && out && leaf && !strncmp(leaf+1,"build-",6)) {
      char count_path[PATH_MAX], plan_path[PATH_MAX]; uint32_t index=0; char flag='0';
      snprintf(count_path,sizeof(count_path),"%s/%s.count",list,leaf+7);
      snprintf(plan_path,sizeof(plan_path),"%s/%s.plan",list,leaf+7);
      int fd=open(count_path,O_RDWR|O_CREAT,0600), plans=open(plan_path,O_RDONLY);
      if(fd<0 || plans<0 || flock(fd,LOCK_EX)<0) return 125;
      if(pread(fd,&index,sizeof(index),0)<0) return 125;
      if(pread(plans,&flag,1,index)<0) return 125; index++;
      if(pwrite(fd,&index,sizeof(index),0)!=sizeof(index)) return 125;
      close(fd);close(plans);random_pick=flag=='1';
    }
    if(compile && leaf && !strncmp(leaf+1,"build-",6) && out && out[0]!='/' && !strstr(out,"..") && (getenv("STUDY_RANDOM") || !strstr(out,"conftest")) && snprintf(marker,sizeof(marker),"%s/%s/%s",list,leaf+7,out)>0 && (getenv("STUDY_RANDOM") ? random_pick : (getenv("STUDY_ALL") || access(marker,F_OK)==0))){
      if(getenv("STUDY_COUNT")){ FILE *f=fopen(getenv("STUDY_COUNT"),"a");if(f){fprintf(f,"%s %s\n",leaf+7,out);fclose(f);} }
      if(!strcmp(policy,"depend")) setenv("CCACHE_DEPEND","1",1);
      if(!strcmp(policy,"bypass")){
        for(int i=2;i<argc;i++) argv[i]=relative_arg(argv[i],base,cwd);
        execv("/usr/bin/gcc",argv+1);return 127;
      }
    }
  }
  execv(backend?backend:"/usr/bin/ccache",argv);
  return 127;
}
