#include <cstdio>
#include <vector>
#include "../AuthorClock/clock_layout.h"
struct C { int w=792,h=272; std::vector<uint8_t> p=std::vector<uint8_t>(792*272,1);
 void drawPixel(int x,int y,uint16_t c){ if(x>=0&&y>=0&&x<w&&y<h) p[y*w+x]=c?1:0; }
 void fillRect(int x,int y,int a,int b,uint16_t c){ for(int j=y;j<y+b;j++)for(int i=x;i<x+a;i++)drawPixel(i,j,c);} };
int main(){ const char* t[]={"Setting the time\x85","Can't reach the Wi-Fi to set the time. Check the name and password in config.h. Trying again in a minute."};
 const char* a[]={"Author Clock","Hogwarts Wifi"};
 for(int k=0;k<2;k++){ C c; clk::Page p={792,272,t[k],0,0,"",a[k],""}; clk::drawPage(c,p);
  char n[32]; snprintf(n,32,"msg%d.pgm",k); FILE*f=fopen(n,"wb"); fprintf(f,"P5 792 272 255\n"); for(auto v:c.p) fputc(v?255:0,f); fclose(f);} }
