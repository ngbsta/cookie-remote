// post <window class> <message> <w> <l>: posts a message, or min/restore/say
#include <windows.h>
#include <stdio.h>
int main(int n,char**v) { if(!strcmp(v[1],"clipboard")) { if(OpenClipboard(0)) { HANDLE h=GetClipboardData(CF_UNICODETEXT); if(h) { char b[600]={0}; WideCharToMultiByte(65001,0,GlobalLock(h),-1,b,599,0,0); puts(b); } CloseClipboard(); } return 0; }
 if(!strcmp(v[1],"hold")) { OpenClipboard(0); Sleep(atoi(v[2])); CloseClipboard(); return 0; }
 HWND h=FindWindowA(v[1],0); if(n>2&&!strcmp(v[2],"there")) { printf("%s %d\n",h?"there":"none",h?IsWindowVisible(h):0); return 0; } if(!h) { puts("no window"); return 1; }
 if(!strcmp(v[2],"min")) ShowWindowAsync(h,SW_MINIMIZE); else if(!strcmp(v[2],"restore")) ShowWindowAsync(h,SW_RESTORE); else PostMessageA(h,strtoul(v[2],0,0),strtoull(v[3],0,0),strtoull(v[4],0,0)); return 0; }
