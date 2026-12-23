// A stand-in for EmbeddedBrowserWebView.dll: same doors, nothing behind them. Writes down everything it is asked.
#include <windows.h>
#include <stdio.h>
#include <stdarg.h>
typedef struct { void **v; LONG refs; const char *name; } Obj;
typedef HRESULT (*Inv)(void*, void*, void*); typedef HRESULT (*InvH)(void*, HRESULT, void*);
static void say(const char *f, ...) { FILE *o=fopen("C:\\fake.log","a"); if(!o) return; va_list a; va_start(a,f); fprintf(o,"%lu ",GetTickCount()); vfprintf(o,f,a); fputc('\n',o); va_end(a); fclose(o); }
static int mode(const char *k) { FILE *f=fopen("C:\\fake.mod","r"); char b[64]; int n=0; if(!f) return 0; while(fgets(b,64,f)) if(!strncmp(b,k,strlen(k))) n=atoi(b+strlen(k)); fclose(f); return n; }
static HRESULT stub(Obj*o) { say("unexpected %s",o->name); return E_NOTIMPL; }
static HRESULT fine(Obj*o) { return S_OK; }
static HRESULT qi(Obj*o, REFIID i, void**p) { *p=o; InterlockedIncrement(&o->refs); return S_OK; }
static ULONG add(Obj*o) { return InterlockedIncrement(&o->refs); }
static ULONG rel(Obj*o) { LONG n=InterlockedDecrement(&o->refs); if(n==0) say("freed %s",o->name); if(n<0) say("RELEASED TOO OFTEN %s",o->name); return n; }
static Obj *mk(const char*n, int len) { Obj*o=calloc(1,sizeof*o); o->v=calloc(len,sizeof(void*)); for(int i=0;i<len;i++) o->v[i]=stub; o->v[0]=qi;o->v[1]=add;o->v[2]=rel; o->refs=1; o->name=n; return o; }
#define AR(h) ((ULONG(*)(void*))(*(void***)h)[1])(h)
#define RL(h) ((ULONG(*)(void*))(*(void***)h)[2])(h)
static void *hEnv,*hCtl,*hNav,*hFail; static Obj *env,*ctl,*web,*set,*argP,*argN; static int envFails,ctlFails,closed; static HWND win;
static void drop(void**h) { if(*h) { void*x=*h; *h=0; RL(x); } }
static HRESULT kind(Obj*o,int*k) { *k=0; return S_OK; }
static void CALLBACK tFail(HWND h,UINT m,UINT_PTR id,DWORD t) { KillTimer(0,id); if(hFail) { say("process crashed"); void*f=hFail; AR(f); ((Inv)(*(void***)f)[3])(f,web,argP); RL(f); } }
static void CALLBACK tNav(HWND h,UINT m,UINT_PTR id,DWORD t) { KillTimer(0,id); if(hNav) { say("page loaded"); void*f=hNav; AR(f); ((Inv)(*(void***)f)[3])(f,web,argN); RL(f); int c=mode("crash="); if(c) { SetTimer(0,0,c,tFail); DeleteFileA("C:\\fake.mod"); } } }
static HRESULT nav(Obj*o,PCWSTR u) { say("Navigate %ls",u); SetTimer(0,0,120,tNav); return S_OK; }
static HRESULT aNav(Obj*o,void*h,INT64*t) { AR(h); hNav=h; *t=1; return S_OK; }
static HRESULT aNew(Obj*o,void*h,INT64*t) { *t=2; return S_OK; }
static HRESULT aFail(Obj*o,void*h,INT64*t) { AR(h); hFail=h; *t=3; return S_OK; }
static HRESULT gSet(Obj*o,Obj**p) { *p=set; add(set); return S_OK; }
static HRESULT vis(Obj*o,BOOL b) { say("visible %d",b); return S_OK; }
static HRESULT bnd(Obj*o,RECT r) { say("size %ld,%ld,%ld,%ld",r.left,r.top,r.right,r.bottom); return S_OK; }
static HRESULT foc(Obj*o,int why) { say("focus"); return S_OK; }
static HRESULT mov(Obj*o) { return S_OK; }
static HRESULT col(Obj*o,struct{BYTE A,R,G,B;}c) { say("background %d %d %d %d",c.A,c.R,c.G,c.B); return S_OK; }
static HRESULT cls(Obj*o) { say("Close"); closed++; drop(&hNav); drop(&hFail); return S_OK; }
static HRESULT gWeb(Obj*o,Obj**p) { *p=web; add(web); return S_OK; }
static void CALLBACK tCtl(HWND h,UINT m,UINT_PTR id,DWORD t) { KillTimer(0,id); void*f=hCtl; hCtl=0; if(ctlFails<mode("failctl=")) { ctlFails++; say("controller error"); ((InvH)(*(void***)f)[3])(f,0x8007139F,0); RL(f); return; }
  ctl=mk("controller",28); web=mk("page",61); set=mk("settings",37); for(int i=3;i<37;i++) set->v[i]=fine; web->v[3]=gSet; web->v[5]=nav; web->v[15]=aNav; web->v[25]=aFail; web->v[44]=aNew; ctl->v[4]=vis; ctl->v[6]=bnd; ctl->v[12]=foc; ctl->v[23]=mov; ctl->v[24]=cls; ctl->v[25]=gWeb; ctl->v[27]=col;
  say("controller ready"); ((InvH)(*(void***)f)[3])(f,S_OK,ctl); RL(f); rel(ctl); rel(web); rel(set); }
static HRESULT cCtl(Obj*o,HWND h,void*f) { win=h; AR(f); hCtl=f; SetTimer(0,0,60,tCtl); return S_OK; }
static void CALLBACK tEnv(HWND h,UINT m,UINT_PTR id,DWORD t) { KillTimer(0,id); void*f=hEnv; hEnv=0; if(envFails<mode("failenv=")) { envFails++; say("environment error"); ((InvH)(*(void***)f)[3])(f,0x80004005,0); RL(f); return; }
  env=mk("environment",8); env->v[3]=cCtl; argP=mk("crashed",4); argP->v[3]=kind; argN=mk("finished",6); say("environment ready"); ((InvH)(*(void***)f)[3])(f,S_OK,env); RL(f); rel(env); }
__declspec(dllexport) HRESULT CreateWebViewEnvironmentWithOptionsInternal(BOOLEAN a,int type,PCWSTR data,IUnknown*opt,void*h) { say("open %d %d %ls %p",a,type,data,opt); AR(h); hEnv=h; if(!mode("say=")) envFails=envFails; SetTimer(0,0,40,tEnv); return S_OK; }
