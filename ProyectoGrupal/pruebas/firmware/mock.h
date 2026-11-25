#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <cctype>
#include <string>
#include <algorithm>
#define F(x) x
#define LOW 0
#define HIGH 1
#define OUTPUT 1
#define INPUT_PULLUP 2
using std::min;
static unsigned long T_US = 0;
unsigned long micros(){ return T_US; }
unsigned long millis(){ return T_US/1000; }
long constrain(long v,long a,long b){return v<a?a:(v>b?b:v);}
// mesa física: posición real del motor (en pasos) por eje según pines
int pinv[20]; long real[2]={-3000, 5000}; int lastphase[2]={0,0};
int phase_of(int base){ // decode seq
  const uint8_t S[8][4]={{1,0,0,0},{1,1,0,0},{0,1,0,0},{0,1,1,0},{0,0,1,0},{0,0,1,1},{0,0,0,1},{1,0,0,1}};
  for(int f=0;f<8;f++){bool ok=true;for(int i=0;i<4;i++) if(S[f][i]!=pinv[base+i]) ok=false; if(ok) return f;} return -1;}
void pinMode(int,int){}
void digitalWrite(int p,int v){ pinv[p]=v;
  int ax = (p>=4&&p<=7)?0:((p>=8&&p<=11)?1:-1); if(ax<0) return;
  int f=phase_of(ax==0?4:8); if(f<0) return; int d=(f-lastphase[ax]+8)%8; if(d==1) real[ax]++; else if(d==7) real[ax]--; lastphase[ax]=f; }
int digitalRead(int p){ if(p==2) return real[0] <= -3000-20000 ? LOW: HIGH; if(p==3) return real[1] <= 5000-15000 ? LOW:HIGH; return HIGH; }
struct S_ { std::string in; void begin(long){} int available(){return in.size();} char read(){char c=in[0]; in.erase(0,1); return c;}
 template<class T> void print(T v){ std::string s=std::to_string(v); fputs(s.c_str(),stdout);} void print(const char*s){fputs(s,stdout);} void print(char c){putchar(c);}
 template<class T> void println(T v){print(v);putchar('\n');} void println(const char*s){puts(s);} } Serial;
