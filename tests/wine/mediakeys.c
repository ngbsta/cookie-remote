// Writes down the media keys that are pressed, as a program without a player would get them.
#include <windows.h>
#include <stdio.h>
int main(void) { static const char *n[]={"next","previous","stop","play/pause"}; for(int i=0;i<4;i++) RegisterHotKey(0,i,0,0xb0+i); MSG m; while(GetMessageA(&m,0,0,0)>0) if(m.message==WM_HOTKEY) { FILE*o=fopen("C:\\media.log","a"); if(o) { fprintf(o,"key %s\n",n[m.wParam]); fclose(o); } } }
