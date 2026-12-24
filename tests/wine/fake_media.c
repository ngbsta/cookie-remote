// A stand-in for Windows' media sessions (Windows.Media.Control) and the reader for cover pictures. What plays is told in C:\media.txt,
// what the remote asks for is written to C:\media.log. Lines: id|title|artist|album|playing|position s|length s|shuffle|repeat|rate ok|cover file|slow
#include <windows.h>
#include <stdio.h>
typedef struct Obj { void **v, **info; LONG refs; int i, wait; DWORD born; struct Obj *obj; double num; BYTE *data; UINT len, at; } Obj;
typedef struct { char id[128]; WCHAR s[4][256]; int play, pos, dur, shuf, rep, rate, slow; char cover[64]; } Ses;
static Ses S[4]; static int N; static LONGLONG stamp; static CRITICAL_SECTION L;
static const IID kInfo={0x36,0,0,{0xc0,0,0,0,0,0,0,0x46}}, kAgile={0x94ea2b94,0xe9cc,0x49e0,{0xc0,0xff,0xee,0x64,0xca,0x8f,0x5b,0x90}}, kMarshal={3,0,0,{0xc0,0,0,0,0,0,0,0x46}};
static LONGLONG now(void) { FILETIME f; GetSystemTimeAsFileTime(&f); return ((LONGLONG)f.dwHighDateTime<<32)|f.dwLowDateTime; }
static void say(const char*f,double a) { FILE*o=fopen("C:\\media.log","a"); if(o) { fprintf(o,f,a); fputc('\n',o); fclose(o); } }
static HRESULT str(const WCHAR*s, void**h) { static HRESULT(WINAPI*mk)(const WCHAR*,UINT,void**); if(!mk) mk=(void*)GetProcAddress(LoadLibraryA("combase.dll"),"WindowsCreateString"); return mk(s,lstrlenW(s),h); }
static void world(void) { static FILETIME seen; WIN32_FILE_ATTRIBUTE_DATA a; EnterCriticalSection(&L); if(GetFileAttributesExA("C:\\media.txt",0,&a)&&CompareFileTime(&a.ftLastWriteTime,&seen)) { seen=a.ftLastWriteTime; FILE*f=fopen("C:\\media.txt","rb"); char b[1024]; N=0; while(f&&fgets(b,1024,f)&&N<4) { char*p=b,*c[12]={0}; for(int i=0;i<12&&p;i++) { c[i]=p; p=strpbrk(p,"|\r\n"); if(p) *p++=0; } if(!c[11]) continue; Ses*s=&S[N++]; memset(s,0,sizeof*s); lstrcpynA(s->id,c[0],128); for(int i=0;i<4;i++) MultiByteToWideChar(65001,0,c[i],-1,s->s[i],256); s->play=atoi(c[4]); s->pos=atoi(c[5]); s->dur=atoi(c[6]); s->shuf=atoi(c[7]); s->rep=atoi(c[8]); s->rate=atoi(c[9]); lstrcpynA(s->cover,c[10],64); s->slow=atoi(c[11]); } if(f) fclose(f); stamp=now()-50000000LL; } LeaveCriticalSection(&L); }
static HRESULT WINAPI qi(Obj*o, REFIID i, void**p) { if(IsEqualGUID(i,&kAgile)||IsEqualGUID(i,&kMarshal)) { *p=0; return E_NOINTERFACE; } if(IsEqualGUID(i,&kInfo)) { if(!o->info) { *p=0; return E_NOINTERFACE; } *p=&o->info; } else *p=o; InterlockedIncrement(&o->refs); return S_OK; }
static ULONG WINAPI add(Obj*o) { return InterlockedIncrement(&o->refs); }
static ULONG WINAPI rel(Obj*o) { LONG n=InterlockedDecrement(&o->refs); if(n<0) say("RELEASED TOO OFTEN",0); if(n==0) { if(o->obj) rel(o->obj); free(o->data); free(o->v); free(o); } return n; }
static HRESULT WINAPI no(void*o) { say("unexpected call",0); return E_NOTIMPL; }
static Obj *mk(int len) { Obj*o=calloc(1,sizeof*o); o->v=calloc(len,8); for(int i=0;i<len;i++) o->v[i]=no; o->v[0]=qi; o->v[1]=add; o->v[2]=rel; o->refs=1; o->born=GetTickCount(); return o; }
// ---- answers that take a moment
#define ME(p) ((Obj*)((char*)(p)-offsetof(Obj,info)))
static HRESULT WINAPI iqi(void*p, REFIID i, void**q) { return qi(ME(p),i,q); } static ULONG WINAPI iadd(void*p) { return add(ME(p)); } static ULONG WINAPI irel(void*p) { return rel(ME(p)); }
static HRESULT WINAPI ist(void*p,int*s) { Obj*o=ME(p); *s=GetTickCount()-o->born>=(DWORD)o->wait; return S_OK; }
static void *I[11]={iqi,iadd,irel,no,no,no,no,ist,no,no,no};
static HRESULT WINAPI rObj(Obj*o,Obj**r) { if(!o->obj) return E_FAIL; *r=o->obj; add(*r); return S_OK; } static HRESULT WINAPI rB(Obj*o,BYTE*r) { *r=(BYTE)o->num; return S_OK; } static HRESULT WINAPI rU(Obj*o,UINT*r) { *r=(UINT)o->num; return S_OK; }
static HRESULT op(Obj**out,void*get,Obj*res,double n,int ms) { Obj*o=mk(9); o->info=I; o->v[8]=get; o->obj=res; o->num=n; o->wait=ms; *out=o; return S_OK; }
// ---- values that may be missing
static HRESULT WINAPI vD(Obj*o,double*r) { *r=o->num; return S_OK; } static HRESULT WINAPI vI(Obj*o,int*r) { *r=(int)o->num; return S_OK; }
static HRESULT ref(Obj**out,void*get,double n) { Obj*o=mk(7); o->v[6]=get; o->num=n; *out=o; return S_OK; }
// ---- cover: reference, stream, reader
static HRESULT WINAPI sSize(Obj*o,ULONGLONG*r) { *r=o->len; return S_OK; } static HRESULT WINAPI sIn(Obj*o,ULONGLONG at,Obj**r) { Obj*n=mk(9); n->obj=o; add(o); *r=n; return S_OK; }
static HRESULT WINAPI tOpen(Obj*o,Obj**r) { FILE*f=fopen(S[o->i].cover,"rb"); Obj*s=mk(15); s->v[6]=sSize; s->v[8]=sIn; if(f) { fseek(f,0,2); s->len=ftell(f); rewind(f); s->data=malloc(s->len); fread(s->data,1,s->len,f); fclose(f); } return op(r,rObj,s,0,15); }
static HRESULT WINAPI dLoad(Obj*o,UINT n,Obj**r) { UINT k=o->obj->obj->len; o->len=n<k?n:k; return op(r,rU,0,o->len,8); } static HRESULT WINAPI dLen(Obj*o,UINT*r) { *r=o->len-o->at; return S_OK; }
static HRESULT WINAPI dRead(Obj*o,UINT n,BYTE*b) { if(n>o->len-o->at) return 0x8000000B; memcpy(b,o->obj->obj->data+o->at,n); o->at+=n; return S_OK; }
static HRESULT WINAPI dMake(Obj*o,Obj*in,Obj**r) { Obj*d=mk(32); d->obj=in; add(in); d->v[6]=dLen; d->v[14]=dRead; d->v[29]=dLoad; *r=d; return S_OK; }
// ---- one session
static HRESULT WINAPI pT(Obj*o,void**h) { return str(S[o->i].s[1],h); } static HRESULT WINAPI pA(Obj*o,void**h) { return str(S[o->i].s[2],h); } static HRESULT WINAPI pL(Obj*o,void**h) { return str(S[o->i].s[3],h); } static HRESULT WINAPI pE(Obj*o,void**h) { return str(L"",h); }
static HRESULT WINAPI pC(Obj*o,Obj**r) { *r=0; if(!S[o->i].cover[0]) return S_OK; Obj*t=mk(7); t->v[6]=tOpen; t->i=o->i; *r=t; return S_OK; }
static HRESULT WINAPI zero(Obj*o,LONGLONG*r) { *r=0; return S_OK; } static HRESULT WINAPI tEnd(Obj*o,LONGLONG*r) { *r=S[o->i].dur*10000000LL; return S_OK; } static HRESULT WINAPI tPos(Obj*o,LONGLONG*r) { *r=S[o->i].pos*10000000LL; return S_OK; } static HRESULT WINAPI tAt(Obj*o,LONGLONG*r) { *r=stamp; return S_OK; }
static HRESULT WINAPI yes(Obj*o,BYTE*r) { *r=1; return S_OK; } static HRESULT WINAPI cShuf(Obj*o,BYTE*r) { *r=S[o->i].shuf>=0; return S_OK; } static HRESULT WINAPI cRep(Obj*o,BYTE*r) { *r=S[o->i].rep>=0; return S_OK; } static HRESULT WINAPI cRate(Obj*o,BYTE*r) { *r=S[o->i].rate; return S_OK; } static HRESULT WINAPI cPos(Obj*o,BYTE*r) { *r=S[o->i].dur>0; return S_OK; }
static HRESULT WINAPI iCtl(Obj*o,Obj**r) { Obj*c=mk(21); c->i=o->i; for(int k=6;k<21;k++) c->v[k]=yes; c->v[17]=cShuf; c->v[18]=cRep; c->v[19]=cRate; c->v[20]=cPos; *r=c; return S_OK; }
static HRESULT WINAPI iSt(Obj*o,int*r) { *r=S[o->i].play?4:5; return S_OK; } static HRESULT WINAPI iRep(Obj*o,Obj**r) { return ref(r,vI,S[o->i].rep); } static HRESULT WINAPI iRate(Obj*o,Obj**r) { return ref(r,vD,1); } static HRESULT WINAPI iShuf(Obj*o,Obj**r) { return ref(r,rB,S[o->i].shuf>0); }
static HRESULT WINAPI sId(Obj*o,void**h) { return str(S[o->i].s[0],h); }
static HRESULT WINAPI sProp(Obj*o,Obj**r) { Obj*p=mk(17); p->i=o->i; p->v[6]=pT; p->v[8]=pE; p->v[9]=pA; p->v[10]=pL; p->v[15]=pC; return op(r,rObj,p,0,S[o->i].slow?S[o->i].slow:20); }
static HRESULT WINAPI sTime(Obj*o,Obj**r) { Obj*t=mk(12); t->i=o->i; t->v[6]=zero; t->v[7]=tEnd; t->v[8]=zero; t->v[9]=tEnd; t->v[10]=tPos; t->v[11]=tAt; *r=t; return S_OK; }
static HRESULT WINAPI sInfo(Obj*o,Obj**r) { Obj*p=mk(12); p->i=o->i; p->v[6]=iCtl; p->v[7]=iSt; p->v[9]=iRep; p->v[10]=iRate; p->v[11]=iShuf; *r=p; return S_OK; }
#define TIME (S[o->i].slow?S[o->i].slow:10)
static HRESULT WINAPI aTog(Obj*o,Obj**r) { say("play/pause %.0f",o->i); S[o->i].play^=1; return op(r,rB,0,1,TIME); } static HRESULT WINAPI aNext(Obj*o,Obj**r) { say("next %.0f",o->i); return op(r,rB,0,1,TIME); } static HRESULT WINAPI aPrev(Obj*o,Obj**r) { say("previous %.0f",o->i); return op(r,rB,0,1,TIME); }
static HRESULT WINAPI aRep(Obj*o,int m,Obj**r) { say("repeat %.0f",m); S[o->i].rep=m; return op(r,rB,0,1,10); } static HRESULT WINAPI aRate(Obj*o,double m,Obj**r) { say("speed %.2f",m); return op(r,rB,0,1,10); } static HRESULT WINAPI aShuf(Obj*o,BYTE m,Obj**r) { say("shuffle %.0f",m); S[o->i].shuf=m; return op(r,rB,0,1,10); }
static HRESULT WINAPI aPos(Obj*o,LONGLONG t,Obj**r) { say("seek %.0f",t/10000000.0); S[o->i].pos=(int)(t/10000000); stamp=now(); return op(r,rB,0,1,TIME); }
static Obj *ses(int i) { Obj*s=mk(31); s->i=i; s->v[6]=sId; s->v[7]=sProp; s->v[8]=sTime; s->v[9]=sInfo; s->v[16]=aNext; s->v[17]=aPrev; s->v[20]=aTog; s->v[21]=aRep; s->v[22]=aRate; s->v[23]=aShuf; s->v[24]=aPos; return s; }
// ---- all sessions
static HRESULT WINAPI lAt(Obj*o,UINT i,Obj**r) { if((int)i>=o->i) return 0x8000000B; *r=ses(i); return S_OK; } static HRESULT WINAPI lN(Obj*o,UINT*r) { *r=o->i; return S_OK; }
static HRESULT WINAPI xCur(Obj*o,Obj**r) { if(o->at>=(UINT)o->i) return 0x8000000B; *r=ses(o->at); return S_OK; } static HRESULT WINAPI xHas(Obj*o,BYTE*r) { *r=o->at<(UINT)o->i; return S_OK; } static HRESULT WINAPI xGo(Obj*o,BYTE*r) { o->at++; *r=o->at<(UINT)o->i; return S_OK; }
static HRESULT WINAPI yFirst(Obj*o,Obj**r) { Obj*x=mk(10); x->i=o->i; x->v[6]=xCur; x->v[7]=xHas; x->v[8]=xGo; *r=x; return S_OK; }
static HRESULT WINAPI lqi(Obj*o, REFIID i, void**p) { Obj*y=mk(7); y->i=o->i; y->v[6]=yFirst; *p=y; return S_OK; }   // the only thing anyone asks a list for is a walk through it
static HRESULT WINAPI mCur(Obj*o,Obj**r) { world(); *r=N?ses(0):0; return S_OK; } static HRESULT WINAPI mAll(Obj*o,Obj**r) { world(); Obj*l=mk(10); l->i=N; l->v[0]=lqi; l->v[6]=lAt; l->v[7]=lN; *r=l; return S_OK; }
static HRESULT WINAPI fReq(Obj*o,Obj**r) { Obj*m=mk(12); m->v[6]=mCur; m->v[7]=mAll; return op(r,rObj,m,0,30); }
__declspec(dllexport) HRESULT WINAPI DllGetActivationFactory(void*name,Obj**r) { static const WCHAR*(WINAPI*raw)(void*,UINT*); if(!raw) { InitializeCriticalSection(&L); raw=(void*)GetProcAddress(LoadLibraryA("combase.dll"),"WindowsGetStringRawBuffer"); } const WCHAR*n=raw(name,0); Obj*f=mk(7); f->v[6]=wcsstr(n,L"DataReader")?(void*)dMake:(void*)fReq; *r=f; return S_OK; }
__declspec(dllexport) HRESULT WINAPI DllCanUnloadNow(void) { return S_FALSE; }
