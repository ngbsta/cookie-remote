// dxgi.dll in front of Wine's own, which cannot copy the screen: DuplicateOutput gets a stand-in that plays a short story.
//  1. Windows says "not now" twice   2. an empty picture without a time   3. the real desktop
//  4. a box that moves every 16 ms (changed parts), sometimes as a moved window   5. access lost once, then everything again from 1
#define COBJMACROS
#include <initguid.h>
#include <windows.h>
#include <d3d11.h>
#include <dxgi1_2.h>
#include <stdio.h>
typedef struct { void **v; LONG refs; ID3D11Device *dev; ID3D11DeviceContext *ctx; ID3D11Texture2D *tex; int step, bx, by, held; DWORD born, last; RECT dirty[2]; int nd; DXGI_OUTDUPL_MOVE_RECT mv; int nm; } Dup;
static HMODULE real; static int denied, lost, W, H; static unsigned *px;
static void say(const char*f,int a,int b) { FILE*o=fopen("C:\\dxgi.log","a"); if(o) { fprintf(o,f,a,b); fputc('\n',o); fclose(o); } }
static HRESULT qi(Dup*d, REFIID i, void**p) { *p=d; InterlockedIncrement(&d->refs); return S_OK; }
static ULONG add(Dup*d) { return InterlockedIncrement(&d->refs); }
static ULONG rel(Dup*d) { LONG n=InterlockedDecrement(&d->refs); if(!n) { if(d->held) say("closed with a frame held",0,0); say("capture closed",0,0); ID3D11Texture2D_Release(d->tex); ID3D11DeviceContext_Release(d->ctx); ID3D11Device_Release(d->dev); free(d); } return n; }
static void WINAPI desc(Dup*d, DXGI_OUTDUPL_DESC*o) { memset(o,0,sizeof*o); o->ModeDesc.Width=W; o->ModeDesc.Height=H; o->ModeDesc.Format=DXGI_FORMAT_B8G8R8A8_UNORM; o->Rotation=DXGI_MODE_ROTATION_IDENTITY; }
static void box(Dup*d,int x,int y,int w,int h,unsigned c) { unsigned*b=malloc(w*h*4); for(int i=0;i<w*h;i++) b[i]=c?c:px[(y+i/w)*W+x+i%w]; D3D11_BOX r={x,y,0,x+w,y+h,1}; ID3D11DeviceContext_UpdateSubresource(d->ctx,(ID3D11Resource*)d->tex,0,&r,b,w*4,0); free(b); }
static HRESULT WINAPI acq(Dup*d, UINT ms, DXGI_OUTDUPL_FRAME_INFO*i, IDXGIResource**r) {
  if(d->held) { say("previous frame still held",0,0); return DXGI_ERROR_INVALID_CALL; }
  memset(i,0,sizeof*i); DWORD now=GetTickCount(); d->nd=d->nm=0;
  if(d->step==0) { d->step=1; d->born=now; goto give; }                               // empty, no time
  if(d->step==1) { if(now-d->born<120) { Sleep(ms); return DXGI_ERROR_WAIT_TIMEOUT; } D3D11_BOX f={0,0,0,W,H,1}; ID3D11DeviceContext_UpdateSubresource(d->ctx,(ID3D11Resource*)d->tex,0,&f,px,W*4,0); d->step=2; d->last=now; d->dirty[0]=(RECT){0,0,W,H}; d->nd=1; i->LastPresentTime.QuadPart=now; goto give; }
  if(d->step>260 && !lost) { lost=1; say("access lost",0,0); return DXGI_ERROR_ACCESS_LOST; }
  if(now-d->last<16) { DWORD w=16-(now-d->last); if(ms<w) { Sleep(ms); return DXGI_ERROR_WAIT_TIMEOUT; } Sleep(w); }
  d->last=GetTickCount(); { int ox=d->bx, oy=d->by; box(d,ox,oy,160,90,0); d->bx=(d->step*6)%(W-160); d->by=200; box(d,d->bx,d->by,160,90,0xffffc020); d->dirty[0]=(RECT){ox,oy,ox+160,oy+90};
    if(d->step%5==0) { d->mv.SourcePoint=(POINT){ox,oy}; d->mv.DestinationRect=(RECT){d->bx,d->by,d->bx+160,d->by+90}; d->nm=1; d->nd=1; } else { d->dirty[1]=(RECT){d->bx,d->by,d->bx+160,d->by+90}; d->nd=2; } }
  d->step++; i->LastPresentTime.QuadPart=d->last;
give: i->AccumulatedFrames=1; i->TotalMetadataBufferSize=d->nd*sizeof(RECT)+d->nm*sizeof(DXGI_OUTDUPL_MOVE_RECT); d->held=1; return ID3D11Texture2D_QueryInterface(d->tex,&IID_IDXGIResource,(void**)r); }
static HRESULT WINAPI dirt(Dup*d, UINT n, RECT*o, UINT*u) { *u=d->nd*sizeof(RECT); if(n<*u) return DXGI_ERROR_MORE_DATA; memcpy(o,d->dirty,*u); return S_OK; }
static HRESULT WINAPI move(Dup*d, UINT n, DXGI_OUTDUPL_MOVE_RECT*o, UINT*u) { *u=d->nm*sizeof*o; if(n<*u) return DXGI_ERROR_MORE_DATA; memcpy(o,&d->mv,*u); return S_OK; }
static HRESULT WINAPI giv(Dup*d) { if(!d->held) { say("released a frame that is not held",0,0); return DXGI_ERROR_INVALID_CALL; } d->held=0; return S_OK; }
static HRESULT WINAPI no(void*d) { return E_NOTIMPL; }
static HRESULT WINAPI duplicate(IDXGIOutput1*o, IUnknown*u, IDXGIOutputDuplication**out) {
  if(denied++%8<2) { say("not now",0,0); return E_ACCESSDENIED; }
  static void*v[15]={qi,add,rel,no,no,no,no,desc,acq,dirt,move,no,no,no,giv}; Dup*d=calloc(1,sizeof*d); d->v=v; d->refs=1; IUnknown_QueryInterface(u,&IID_ID3D11Device,(void**)&d->dev); ID3D11Device_GetImmediateContext(d->dev,&d->ctx);
  DXGI_OUTPUT_DESC q; IDXGIOutput1_GetDesc(o,&q); W=q.DesktopCoordinates.right-q.DesktopCoordinates.left; H=q.DesktopCoordinates.bottom-q.DesktopCoordinates.top;
  if(!px) { px=malloc(W*H*4); for(int y=0;y<H;y++) for(int x=0;x<W;x++) px[y*W+x]=0xff000000|((x*200/W+30)<<16)|((y*200/H+30)<<8)|(((x/40+y/40)&1)?90:140); }
  D3D11_TEXTURE2D_DESC t={W,H,1,1,DXGI_FORMAT_B8G8R8A8_UNORM,{1,0},D3D11_USAGE_DEFAULT,D3D11_BIND_RENDER_TARGET,0,0}; unsigned*z=calloc(W*H,4); D3D11_SUBRESOURCE_DATA s={z,W*4,0}; HRESULT r=ID3D11Device_CreateTexture2D(d->dev,&t,&s,&d->tex); free(z);
  say("capture started %dx%d",W,H); *out=(IDXGIOutputDuplication*)d; return r; }
static HRESULT patch(HRESULT r, void**f) { static int done; if(FAILED(r)||done) return r; IDXGIAdapter1*a; IDXGIOutput*o; IDXGIOutput1*o1; IDXGIFactory1*g=*f;
  if(SUCCEEDED(IDXGIFactory1_EnumAdapters1(g,0,&a))) { if(SUCCEEDED(IDXGIAdapter1_EnumOutputs(a,0,&o))) { if(SUCCEEDED(IDXGIOutput_QueryInterface(o,&IID_IDXGIOutput1,(void**)&o1))) { void**slot=&((void**)o1->lpVtbl)[22]; DWORD old; VirtualProtect(slot,8,PAGE_READWRITE,&old); *slot=duplicate; VirtualProtect(slot,8,old,&old); done=1; say("in place",0,0); IDXGIOutput1_Release(o1); } IDXGIOutput_Release(o); } IDXGIAdapter1_Release(a); } return r; }
static void *sym(const char*n) { if(!real) real=LoadLibraryA("C:\\windows\\system32\\dxgi_wine.dll"); return GetProcAddress(real,n); }
HRESULT WINAPI CreateDXGIFactory1_(REFIID i, void**f) { return patch(((HRESULT(WINAPI*)(REFIID,void**))sym("CreateDXGIFactory1"))(i,f),f); }
HRESULT WINAPI CreateDXGIFactory_(REFIID i, void**f) { return ((HRESULT(WINAPI*)(REFIID,void**))sym("CreateDXGIFactory"))(i,f); }
HRESULT WINAPI CreateDXGIFactory2_(UINT n, REFIID i, void**f) { return ((HRESULT(WINAPI*)(UINT,REFIID,void**))sym("CreateDXGIFactory2"))(n,i,f); }
HRESULT WINAPI DXGID3D10CreateDevice_(HMODULE a,void*b,void*c,unsigned d,const void*e,unsigned g,void**h) { return ((HRESULT(WINAPI*)(HMODULE,void*,void*,unsigned,const void*,unsigned,void**))sym("DXGID3D10CreateDevice"))(a,b,c,d,e,g,h); }
HRESULT WINAPI DXGID3D10RegisterLayers_(const void*a,UINT b) { return ((HRESULT(WINAPI*)(const void*,UINT))sym("DXGID3D10RegisterLayers"))(a,b); }
