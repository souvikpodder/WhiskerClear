// Single-build Lua module, called synchronously on the game thread.
// Queue local geometry and notify the game of a completed world-space cut.
#include <stdint.h>
typedef unsigned char byte;
__declspec(dllimport) byte * __stdcall GetModuleHandleA(const char *);
typedef int64_t (*Integer)(void *, int, int *);
typedef void (*Push)(void *, int64_t);
typedef struct {int x,y,z;} Coord;
typedef int *(*Insert)(void *, int *, const Coord *, byte *);
typedef void (*PostDig)(void *, const Coord *);
int __stdcall DllMain(void *dll,unsigned reason,void *reserved){return 1;}
static int version(byte *base, unsigned stamp, unsigned size){
    if (!base) return 0;
    byte *pe=base+*(unsigned *)(base+60);
    return *(unsigned *)(pe+8)==stamp && *(unsigned *)(pe+80)==size;
}
static int same(byte *p,const char *s,int n){
    for(int i=0;i<n;i++) if(p[i]!=(byte)s[i])return 0;
    return 1;
}
static int request(byte *sys,byte *view,int idx,Insert insert,PostDig post,PostDig light){
    if(!sys || !view || *(byte **)(sys+0x3958)!=view)return -1;
    byte *terrain=sys+0x2e70;
    int *dims=(int *)terrain;
    int w=dims[3],h=dims[4],d=dims[5];
    if(w<3 || h<3 || d<3 || w>4096 || h>4096 || d>128 ||
       (int64_t)w*h*d!=dims[8] || dims[8]<=0 || dims[8]>76000000)return -2;
    byte *data=*(byte **)(terrain+24), *queue=terrain+0x588;
    if(!data || idx<w*h || idx>=dims[8]-w*h || data[28LL*idx]!=152)return -3;
    if(!*(void **)(sys+0x8c8) || !*(void **)(sys+0xb68) || !*(void **)(sys+0x3a38))return -6;
    byte *cache=sys+0x9b0;
    if(cache[0x158]>1 || cache[0x159]>1 || !*(void **)(sys+0xb78))return -7;
    Coord world={idx%w+dims[0],idx/w%h+dims[1],idx/(w*h)+dims[2]};
    byte *sets[]={queue,terrain+0x768,terrain+0x858,terrain+0x8b8};
    int *count=(int *)(queue+8);
    for(int i=0;i<4;i++){
        byte *set=sets[i];
        int used=*(int *)(set+8);
        if(used<0 || used>dims[8] || used!=*(int *)(set+40) ||
           used>*(int *)(set+12))return -4;
    }
    const Coord delta[]={{0,0,0},{0,0,-1},{0,0,1},{1,0,0},{-1,0,0},{0,1,0},{0,-1,0}};
    for(int i=0;i<7;i++){
        Coord p={idx%w+delta[i].x,idx/w%h+delta[i].y,idx/(w*h)+delta[i].z};
        if(p.x<0 || p.x>=w || p.y<0 || p.y>=h)continue;
        // A buried solid (32) can remain black after the geometry rebuild.
        // Expose only the five solid faces opened by this top-down cut.
        // Never touch other air, diagonal cells or special terrain flags.
        if(i==1 || i>=3){
            byte *flags=data+28LL*(p.x+w*(p.y+h*p.z));
            if(*flags==32)*flags|=0x80;
        }
        // Geometry for all faces, grass and surface lighting for the new
        // and old air cells, ground material for the new air cell only.
        int n=i==0?4:(i==2?3:1);
        for(int j=0;j<n;j++){
            int id=-1;
            if(insert(sets[j],&id,&p,0)!=&id || id<0 || id>=*(int *)(sets[j]+8))return -5;
        }
    }
    Coord local={idx%w,idx/w%h,idx/(w*h)};
    light(terrain,&local);
    post(sys,&world);
    // The incremental pass leaves deleted nodes in the old component.
    // Coalesce cuts until the next native reachability query.
    if(cache[0x158] && !cache[0x159])cache[0x159]=1;
    return *count-*(int *)(queue+52);
}
__declspec(dllexport) int luaopen_clearrefresh(void *L){
    byte *u=GetModuleHandleA("UE4SS.dll"),*g=GetModuleHandleA("Whiskerwood-Win64-Shipping.exe");
    if(!version(u,0x6b33482d,0x1452000) || !version(g,0x9a641f21,0xadd0000) ||
       !same(u+0xcdae90,"\x40\x53\x48\x83\xec\x20\x49\x8b\xd8",9) ||
       !same(u+0xcda1b0,"\x48\x89\x5c\x24\x08\x57\x48\x83\xec\x20",10) ||
       !same(g+0x1f48c30,"\x48\x89\x5c\x24\x10\x48\x89\x6c\x24\x18\x48\x89\x74\x24\x20\x57",16) ||
       !same(g+0x4d79460,"\x40\x55\x53\x57\x41\x56\x48\x8b\xec\x48\x83\xec\x78",13) ||
       !same(g+0x4871a57,"\x4c\x8d\xaa\x68\x07\x00\x00",7) ||
       !same(g+0x48706e0,"\x4c\x8d\xaa\x58\x08\x00\x00",7) ||
       !same(g+0x4870a1a,"\x49\x8d\xb7\xb8\x08\x00\x00",7) ||
       !same(g+0x48b00f0,"\x48\x8b\xc4\x48\x89\x48\x08\x55\x41\x55\x41\x57\x48\x8d\xa8",15) ||
       !same(g+0x4b2421b,"\xc6\x83\x59\x01\x00\x00\x01",7) ||
       !same(g+0x4b26b60,"\x48\x8b\xc4\x48\x81\xec\xa8\x00\x00\x00\x48\x89\x58\xf8",14))return 0;
    Integer arg=(Integer)(u+0xcdae90);
    int ok1,ok2,ok3;
    byte *sys=(byte *)arg(L,1,&ok1), *view=(byte *)arg(L,2,&ok2);
    int idx=(int)arg(L,3,&ok3);
    if(!ok1 || !ok2 || !ok3)return 0;
    int result=request(sys,view,idx,(Insert)(g+0x1f48c30),(PostDig)(g+0x4d79460),(PostDig)(g+0x48b00f0));
    ((Push)(u+0xcda1b0))(L,result);
    return 1;
}

