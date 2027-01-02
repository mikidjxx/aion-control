// AION Grafica3D1 — raymarcher SDF originale CPU (nessuna GPU)
// Forme organiche a smooth-min (metaball scolpite), materiali procedurali,
// ombre morbide, AO, rim fresnel, SSS finta, bump noise. Zero asset esterni.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#ifdef _OPENMP
#include <omp.h>
#endif

typedef struct { float x,y,z; } V3;
static V3 v3(float x,float y,float z){ V3 r={x,y,z}; return r; }
static V3 add(V3 a,V3 b){ return v3(a.x+b.x,a.y+b.y,a.z+b.z); }
static V3 sub(V3 a,V3 b){ return v3(a.x-b.x,a.y-b.y,a.z-b.z); }
static V3 mul(V3 a,float s){ return v3(a.x*s,a.y*s,a.z*s); }
static V3 mulv(V3 a,V3 b){ return v3(a.x*b.x,a.y*b.y,a.z*b.z); }
static float dot(V3 a,V3 b){ return a.x*b.x+a.y*b.y+a.z*b.z; }
static float len(V3 a){ return sqrtf(dot(a,a)); }
static V3 norm(V3 a){ float l=len(a); return l>1e-6f?mul(a,1.0f/l):v3(0,1,0); }
static float clampf(float x,float a,float b){ return x<a?a:(x>b?b:x); }
static float mixf(float a,float b,float t){ return a+(b-a)*t; }
static V3 mixv(V3 a,V3 b,float t){ return v3(mixf(a.x,b.x,t),mixf(a.y,b.y,t),mixf(a.z,b.z,t)); }
static float smin(float a,float b,float k){
  float h=clampf(0.5f+0.5f*(b-a)/k,0,1);
  return mixf(b,a,h)-k*h*(1-h);
}

// materiali
enum { M_SKIN=1,M_MANE,M_TUX,M_SHIRT,M_TIE,M_EYE_A,M_GOLD,M_MOUTH,M_TEETH,
       M_FUR,M_TAN,M_EYE_R,M_SCAR,M_FLOOR,M_LAVA,M_WATER,M_ROCK,M_CROWD,M_FIN,M_EMBER };

typedef struct { float d; int m; } Hit;
static Hit hit(float d,int m){ Hit h={d,m}; return h; }
static Hit hmin(Hit a,Hit b){ return a.d<b.d?a:b; }
static Hit hsmin(Hit a,Hit b,float k){ // smooth solo se stesso materiale
  if(a.m==b.m){ Hit r={smin(a.d,b.d,k),a.m}; return r; }
  return hmin(a,b);
}

static float sdSphere(V3 p,V3 c,float r){ return len(sub(p,c))-r; }
static float sdEllip(V3 p,V3 c,V3 r){
  V3 q=v3((p.x-c.x)/r.x,(p.y-c.y)/r.y,(p.z-c.z)/r.z);
  float k0=len(q);
  V3 q2=v3((p.x-c.x)/(r.x*r.x),(p.y-c.y)/(r.y*r.y),(p.z-c.z)/(r.z*r.z));
  float k1=len(q2);
  return k1>1e-6f? k0*(k0-1.0f)/k1 : -fminf(r.x,fminf(r.y,r.z));
}
static float sdCapsule(V3 p,V3 a,V3 b,float r1,float r2){
  V3 pa=sub(p,a), ba=sub(b,a);
  float h=clampf(dot(pa,ba)/dot(ba,ba),0,1);
  return len(sub(pa,mul(ba,h)))-mixf(r1,r2,h);
}
static float sdRBox(V3 p,V3 c,V3 b,float r){
  V3 q=v3(fabsf(p.x-c.x)-b.x,fabsf(p.y-c.y)-b.y,fabsf(p.z-c.z)-b.z);
  V3 m=v3(fmaxf(q.x,0),fmaxf(q.y,0),fmaxf(q.z,0));
  return len(m)+fminf(fmaxf(q.x,fmaxf(q.y,q.z)),0)-r;
}
static float sdTorus(V3 p,V3 c,float R,float r){
  float qx=sqrtf((p.x-c.x)*(p.x-c.x)+(p.z-c.z)*(p.z-c.z))-R;
  return sqrtf(qx*qx+(p.y-c.y)*(p.y-c.y))-r;
}
static float hash3(int x,int y,int z){
  unsigned h=(unsigned)(x*374761393+y*668265263+z*2147483647);
  h=(h^(h>>13))*1274126177u; return ((h^(h>>16))&0xffffff)/16777216.0f;
}
static float vnoise(V3 p){
  int ix=(int)floorf(p.x),iy=(int)floorf(p.y),iz=(int)floorf(p.z);
  float fx=p.x-ix,fy=p.y-iy,fz=p.z-iz;
  fx=fx*fx*(3-2*fx); fy=fy*fy*(3-2*fy); fz=fz*fz*(3-2*fz);
  float a=mixf(hash3(ix,iy,iz),hash3(ix+1,iy,iz),fx);
  float b=mixf(hash3(ix,iy+1,iz),hash3(ix+1,iy+1,iz),fx);
  float c=mixf(hash3(ix,iy,iz+1),hash3(ix+1,iy,iz+1),fx);
  float d=mixf(hash3(ix,iy+1,iz+1),hash3(ix+1,iy+1,iz+1),fx);
  return mixf(mixf(a,b,fy),mixf(c,d,fy),fz);
}
static float fbm(V3 p){ return 0.6f*vnoise(p)+0.4f*vnoise(mul(p,2.3f)); }

static float T; // tempo animazione 0..1

static Hit scene(V3 p){
  float bobA=0.05f*sinf(T*12.56f);
  float roar=powf(fmaxf(0,sinf(T*6.283f)),2.0f);          // picco ruggito
  float beat=powf(fmaxf(0,sinf(T*12.56f+1.2f)),3.0f);     // chest-beat rivale
  Hit h=hit(1e5f,0);

  // ---- pavimento arena + fossato + anello oro ----
  float rr=sqrtf(p.x*p.x+(p.z+0.6f)*(p.z+0.6f));
  float floorD=p.y; // piano y=0
  int fm = (rr>3.05f&&rr<3.85f)? M_WATER : M_FLOOR;
  if(rr>3.85f) floorD=p.y+0.35f;
  h=hmin(h,hit(floorD,fm));
  h=hmin(h,hit(sdTorus(p,v3(0,0.02f,-0.6f),2.55f,0.045f),M_GOLD));
  // rocce foreground
  h=hsmin(h,hit(sdEllip(p,v3(-2.5f,-0.25f,2.6f),v3(0.9f,0.55f,0.7f)),M_ROCK),0.2f);
  h=hsmin(h,hit(sdEllip(p,v3(2.6f,-0.3f,2.4f),v3(1.0f,0.6f,0.8f)),M_ROCK),0.2f);
  h=hsmin(h,hit(sdEllip(p,v3(0.2f,-0.55f,3.1f),v3(1.3f,0.5f,0.6f)),M_ROCK),0.2f);
  // vulcani fondo
  h=hmin(h,hit(sdCapsule(p,v3(-3.5f,0,-7.0f),v3(-3.5f,3.9f,-7.0f),2.4f,0.5f),M_ROCK));
  h=hmin(h,hit(sdCapsule(p,v3(3.8f,0,-8.0f),v3(3.8f,3.2f,-8.0f),2.0f,0.42f),M_ROCK));
  h=hmin(h,hit(sdSphere(p,v3(-3.5f,3.95f,-7.0f),0.4f),M_LAVA));
  h=hmin(h,hit(sdSphere(p,v3(3.8f,3.25f,-8.0f),0.32f),M_LAVA));
  // tribune + pubblico (ripetizione, bounding check)
  if(p.z<-2.2f && p.y>0.6f && p.y<3.4f && fabsf(p.x)<5.2f){
    for(int row=0;row<3;row++){
      float y=1.15f+row*0.62f+0.07f*sinf(T*25.0f+row*1.7f);
      float z=-3.4f-row*0.55f;
      float cell=0.52f;
      float gx=p.x/cell;
      float id=floorf(gx);
      float lx=(gx-id-0.5f)*cell;
      float hop=0.09f*fabsf(sinf(T*18.0f+id*2.3f+row));
      V3 q=v3(lx,p.y-(y+hop),p.z-z);
      float d=sdEllip(q,v3(0,0,0),v3(0.20f,0.24f,0.18f));
      d=smin(d,sdSphere(q,v3(-0.09f,0.30f,0),0.055f),0.05f); // corna/orecchie
      d=smin(d,sdSphere(q,v3( 0.09f,0.30f,0),0.055f),0.05f);
      h=hmin(h,hit(d,M_CROWD));
    }
  }
  // megalodonte: pinna + dorso nel fossato (uno solo, a sinistra fondo)
  {
    float swim=0.25f*sinf(T*6.283f);
    V3 fc=v3(-2.45f+swim,0.02f,-2.05f);
    float fin=sdCapsule(p,add(fc,v3(-0.28f,0,0)),add(fc,v3(0.05f,0.62f,0)),0.30f,0.02f);
    fin=fmaxf(fin,fabsf(p.z-fc.z)-0.07f); // appiattisci
    h=hmin(h,hit(fin,M_FIN));
    h=hsmin(h,hit(sdEllip(p,add(fc,v3(-0.45f,-0.18f,0)),v3(0.75f,0.30f,0.34f)),M_FIN),0.15f);
  }

  // ================= AION (sinistra, 2.6m) =================
  {
    float ax=-0.92f, ay=bobA-0.10f*roar; // crouch sul ruggito
    V3 hip=v3(ax,0.95f+ay,0), chest=v3(ax,1.62f+ay+0.06f*roar,0.05f*roar);
    // gambe smoking + scarpe
    h=hsmin(h,hit(sdCapsule(p,v3(ax-0.20f,0.95f+ay,0),v3(ax-0.30f,0.18f,0.05f),0.20f,0.13f),M_TUX),0.12f);
    h=hsmin(h,hit(sdCapsule(p,v3(ax+0.20f,0.95f+ay,0),v3(ax+0.34f,0.18f,-0.05f),0.20f,0.13f),M_TUX),0.12f);
    h=hmin(h,hit(sdEllip(p,v3(ax-0.32f,0.09f,0.16f),v3(0.17f,0.09f,0.30f)),M_TUX));
    h=hmin(h,hit(sdEllip(p,v3(ax+0.36f,0.09f,0.06f),v3(0.17f,0.09f,0.30f)),M_TUX));
    // torso smoking scolpito (petto largo, vita stretta)
    h=hsmin(h,hit(sdEllip(p,hip,v3(0.42f,0.34f,0.30f)),M_TUX),0.18f);
    h=hsmin(h,hit(sdEllip(p,v3(ax,1.30f+ay,0),v3(0.40f,0.36f,0.29f)),M_TUX),0.18f);
    h=hsmin(h,hit(sdEllip(p,chest,v3(0.52f,0.38f,0.33f)),M_TUX),0.18f);
    h=hsmin(h,hit(sdSphere(p,v3(ax-0.50f,1.78f+ay,0),0.24f),M_TUX),0.14f); // spalle
    h=hsmin(h,hit(sdSphere(p,v3(ax+0.50f,1.78f+ay,0),0.24f),M_TUX),0.14f);
    // camicia + cravatta oro
    h=hmin(h,hit(sdEllip(p,v3(ax,1.52f+ay,0.24f),v3(0.20f,0.34f,0.16f)),M_SHIRT));
    h=hmin(h,hit(sdCapsule(p,v3(ax,1.80f+ay,0.34f),v3(ax,1.18f+ay,0.36f),0.075f,0.11f),M_TIE));
    // braccia: sinistra giù artiglio, destra alzata pugno sul ruggito
    float raise=roar;
    V3 shL=v3(ax-0.52f,1.76f+ay,0); V3 elL=mixv(v3(ax-0.78f,1.25f+ay,0.18f),v3(ax-0.88f,1.95f+ay,0.22f),roar); V3 haL=mixv(v3(ax-0.70f,0.82f+ay,0.38f),v3(ax-0.72f,2.52f+ay,0.34f),roar);
    V3 shR=v3(ax+0.52f,1.76f+ay,0);
    V3 elR=v3(ax+0.80f,1.28f+ay,0.15f); (void)raise;
    V3 haR=v3(ax+0.72f,0.88f+ay,0.35f);
    h=hsmin(h,hit(sdCapsule(p,shL,elL,0.17f,0.13f),M_TUX),0.10f);
    h=hsmin(h,hit(sdCapsule(p,elL,haL,0.13f,0.10f),M_TUX),0.08f);
    h=hsmin(h,hit(sdCapsule(p,shR,elR,0.17f,0.13f),M_TUX),0.10f);
    h=hsmin(h,hit(sdCapsule(p,elR,haR,0.13f,0.10f),M_TUX),0.08f);
    // mani grandi cartoon + artigli
    h=hsmin(h,hit(sdEllip(p,haL,v3(0.17f,0.20f,0.15f)),M_SKIN),0.08f);
    h=hsmin(h,hit(sdEllip(p,haR,v3(0.18f,0.20f,0.16f)),M_SKIN),0.08f);
    for(int i=-1;i<=1;i++){
      h=hmin(h,hit(sdCapsule(p,add(haL,v3(i*0.11f,-0.14f,0.08f)),add(haL,v3(i*0.15f,-0.34f,0.16f)),0.045f,0.008f),M_TEETH));
      h=hmin(h,hit(sdCapsule(p,add(haR,v3(i*0.11f,0.14f,0.06f)),add(haR,v3(i*0.15f,0.32f,0.12f)),0.045f,0.008f),M_TEETH));
    }
    // testa squalo scolpita: cranio+muso affusolato+guance+arcate (smooth-min)
    V3 hc=v3(ax,2.28f+ay+0.10f*roar,0.10f*roar);
    float head=sdEllip(p,hc,v3(0.40f,0.38f,0.42f));
    head=smin(head,sdCapsule(p,add(hc,v3(0,-0.04f,0.12f)),add(hc,v3(0,-0.14f,0.72f)),0.27f,0.075f),0.15f); // muso
    head=smin(head,sdSphere(p,add(hc,v3(-0.30f,-0.16f,0.18f)),0.20f),0.14f); // guance
    head=smin(head,sdSphere(p,add(hc,v3( 0.30f,-0.16f,0.18f)),0.20f),0.14f);
    head=smin(head,sdEllip(p,add(hc,v3(0,0.24f,0.30f)),v3(0.34f,0.14f,0.22f)),0.10f); // arcata brow
    head=smin(head,sdCapsule(p,add(hc,v3(0,-0.30f,-0.05f)),v3(ax,1.82f+ay,0),0.24f,0.26f),0.14f); // collo
    // mascella inferiore che si apre sul ruggito
    float jaw=0.34f*roar;
    V3 jawC=add(hc,v3(0,-0.34f-jaw,0.34f-0.10f*roar));
    head=smin(head,sdEllip(p,jawC,v3(0.27f,0.13f,0.42f)),0.10f);
    h=hmin(h,hit(head,M_SKIN));
    // interno bocca + denti (1 oro)
    h=hmin(h,hit(sdEllip(p,add(hc,v3(0,-0.26f-0.5f*jaw,0.40f)),v3(0.20f,0.08f+0.42f*jaw,0.30f)),M_MOUTH));
    for(int i=0;i<5;i++){
      float tx=ax-0.20f+i*0.10f;
      int tm=(i==3)?M_GOLD:M_TEETH; // esattamente 1 dente oro
      h=hmin(h,hit(sdCapsule(p,v3(tx,hc.y-0.20f,0.62f),v3(tx,hc.y-0.34f-0.4f*jaw,0.64f),0.032f,0.004f),tm));
      h=hmin(h,hit(sdCapsule(p,v3(tx,jawC.y+0.08f,0.58f),v3(tx,jawC.y+0.20f,0.60f),0.028f,0.004f),M_TEETH));
    }
    // occhi ambra + brow arrabbiate
    h=hmin(h,hit(sdSphere(p,add(hc,v3(-0.20f,0.12f,0.42f)),0.085f),M_EYE_A));
    h=hmin(h,hit(sdSphere(p,add(hc,v3( 0.20f,0.12f,0.42f)),0.085f),M_EYE_A));
    h=hmin(h,hit(sdSphere(p,add(hc,v3(-0.20f,0.12f,0.50f)),0.038f),M_SCAR));
    h=hmin(h,hit(sdSphere(p,add(hc,v3( 0.20f,0.12f,0.50f)),0.038f),M_SCAR));
    h=hmin(h,hit(sdCapsule(p,add(hc,v3(-0.34f,0.30f,0.38f)),add(hc,v3(-0.07f,0.22f-0.05f*roar,0.45f)),0.042f,0.034f),M_MANE));
    h=hmin(h,hit(sdCapsule(p,add(hc,v3( 0.34f,0.30f,0.38f)),add(hc,v3( 0.07f,0.22f-0.05f*roar,0.45f)),0.042f,0.034f),M_MANE));
    // criniera leone: ciocche coniche radiali (bounding sphere)
    V3 mc=add(hc,v3(0,0.05f,-0.18f));
    if(len(sub(p,mc))<1.25f){
      float flare=1.0f+0.18f*roar;
      for(int i=0;i<18;i++){
        float a=i/18.0f*6.283f+0.12f*sinf(T*12.56f+i);
        float ca=cosf(a),sa=sinf(a);
        if(sa<-0.55f) continue; // libera il collo
        V3 base=add(mc,v3(ca*0.34f,sa*0.36f,-0.05f));
        float L=(0.34f+0.15f*hash3(i,7,3))*flare;
        V3 tip=add(mc,v3(ca*(0.34f+L),sa*(0.36f+L)-0.16f,-0.16f));
        h=hsmin(h,hit(sdCapsule(p,base,tip,0.155f,0.02f),M_MANE),0.07f);
      }
      h=hsmin(h,hit(sdEllip(p,mc,v3(0.46f,0.48f,0.30f)),M_MANE),0.16f);
    } else {
      h=hmin(h,hit(len(sub(p,mc))-0.95f,M_MANE));
    }
  }

  // ================= RIVALE gorilla (destra, 4.2m = 1.615x) =================
  {
    float gx=1.02f;
    float gy=0.06f*sinf(T*12.56f+2.0f)-0.08f*beat;
    // gambe corte massicce
    h=hsmin(h,hit(sdCapsule(p,v3(gx-0.42f,1.25f+gy,0),v3(gx-0.55f,0.30f,0.10f),0.34f,0.24f),M_FUR),0.16f);
    h=hsmin(h,hit(sdCapsule(p,v3(gx+0.42f,1.25f+gy,0),v3(gx+0.58f,0.30f,-0.05f),0.34f,0.24f),M_FUR),0.16f);
    h=hmin(h,hit(sdEllip(p,v3(gx-0.58f,0.14f,0.30f),v3(0.26f,0.14f,0.44f)),M_FUR));
    h=hmin(h,hit(sdEllip(p,v3(gx+0.62f,0.14f,0.16f),v3(0.26f,0.14f,0.44f)),M_FUR));
    // torso enorme: bacino, pancia, petto, trapezio, spalle
    h=hsmin(h,hit(sdEllip(p,v3(gx,1.45f+gy,0),v3(0.72f,0.55f,0.52f)),M_FUR),0.24f);
    h=hsmin(h,hit(sdEllip(p,v3(gx,2.05f+gy,0.05f),v3(0.78f,0.62f,0.58f)),M_FUR),0.24f);
    h=hsmin(h,hit(sdEllip(p,v3(gx,2.75f+gy,0),v3(0.88f,0.58f,0.55f)),M_FUR),0.24f);
    h=hsmin(h,hit(sdEllip(p,v3(gx,3.25f+gy,-0.10f),v3(0.70f,0.42f,0.50f)),M_FUR),0.22f);
    h=hsmin(h,hit(sdSphere(p,v3(gx-0.85f,3.05f+gy,0),0.40f),M_FUR),0.18f);
    h=hsmin(h,hit(sdSphere(p,v3(gx+0.85f,3.05f+gy,0),0.40f),M_FUR),0.18f);
    // petto tan scolpito (due pec)
    h=hmin(h,hit(sdEllip(p,v3(gx,2.68f+gy,0.34f),v3(0.50f,0.36f,0.26f)),M_TAN));
    h=hmin(h,hit(sdEllip(p,v3(gx,2.05f+gy,0.40f),v3(0.44f,0.46f,0.22f)),M_TAN));
    // braccia lunghe: chest-beat alternato
    float bL=beat, bR=powf(fmaxf(0,sinf(T*12.56f+4.3f)),3.0f);
    V3 shL=v3(gx-0.88f,3.02f+gy,0), shR=v3(gx+0.88f,3.02f+gy,0);
    V3 elL=mixv(v3(gx-1.25f,2.15f+gy,0.25f),v3(gx-1.05f,2.45f+gy,0.55f),bL);
    V3 haL=mixv(v3(gx-1.15f,1.25f+gy,0.45f),v3(gx-0.30f,2.72f+gy,0.78f),bL);
    V3 elR=mixv(v3(gx+1.28f,2.12f+gy,0.20f),v3(gx+1.08f,2.48f+gy,0.52f),bR);
    V3 haR=mixv(v3(gx+1.20f,1.22f+gy,0.42f),v3(gx+0.30f,2.72f+gy,0.78f),bR);
    h=hsmin(h,hit(sdCapsule(p,shL,elL,0.30f,0.23f),M_FUR),0.14f);
    h=hsmin(h,hit(sdCapsule(p,elL,haL,0.23f,0.19f),M_FUR),0.12f);
    h=hsmin(h,hit(sdCapsule(p,shR,elR,0.30f,0.23f),M_FUR),0.14f);
    h=hsmin(h,hit(sdCapsule(p,elR,haR,0.23f,0.19f),M_FUR),0.12f);
    // pugni enormi con nocche
    h=hsmin(h,hit(sdEllip(p,haL,v3(0.27f,0.25f,0.27f)),M_TAN),0.10f);
    h=hsmin(h,hit(sdEllip(p,haR,v3(0.27f,0.25f,0.27f)),M_TAN),0.10f);
    for(int i=0;i<4;i++){
      float ox=-0.18f+i*0.12f;
      h=hsmin(h,hit(sdSphere(p,add(haL,v3(ox,0.16f,0.18f)),0.085f),M_TAN),0.05f);
      h=hsmin(h,hit(sdSphere(p,add(haR,v3(ox,0.16f,0.18f)),0.085f),M_TAN),0.05f);
    }
    // testa: cranio, cresta, brow ridge pesante, muso prognato
    V3 hc=v3(gx,3.78f+gy+0.05f*beat,0.08f);
    float head=sdEllip(p,hc,v3(0.48f,0.46f,0.48f));
    head=smin(head,sdEllip(p,add(hc,v3(0,0.42f,-0.08f)),v3(0.30f,0.26f,0.40f)),0.16f); // cresta
    head=smin(head,sdEllip(p,add(hc,v3(0,0.24f,0.34f)),v3(0.46f,0.15f,0.22f)),0.10f);  // brow
    head=smin(head,sdSphere(p,add(hc,v3(-0.38f,-0.10f,0.15f)),0.26f),0.14f);
    head=smin(head,sdSphere(p,add(hc,v3( 0.38f,-0.10f,0.15f)),0.26f),0.14f);
    h=hmin(h,hit(head,M_FUR));
    // muso tan + mascella + zanne
    float jaw=0.16f*beat;
    h=hmin(h,hit(sdEllip(p,add(hc,v3(0,-0.28f,0.38f)),v3(0.36f,0.26f,0.34f)),M_TAN));
    h=hmin(h,hit(sdEllip(p,add(hc,v3(0,-0.52f-jaw,0.34f)),v3(0.32f,0.15f,0.32f)),M_TAN));
    h=hmin(h,hit(sdEllip(p,add(hc,v3(0,-0.42f-0.5f*jaw,0.52f)),v3(0.26f,0.09f+0.4f*jaw,0.20f)),M_MOUTH));
    h=hmin(h,hit(sdCapsule(p,add(hc,v3(-0.22f,-0.52f-jaw,0.58f)),add(hc,v3(-0.22f,-0.30f,0.60f)),0.045f,0.006f),M_TEETH));
    h=hmin(h,hit(sdCapsule(p,add(hc,v3( 0.22f,-0.52f-jaw,0.58f)),add(hc,v3( 0.22f,-0.30f,0.60f)),0.045f,0.006f),M_TEETH));
    // narici
    h=hmin(h,hit(sdSphere(p,add(hc,v3(-0.11f,-0.22f,0.66f)),0.04f),M_SCAR));
    h=hmin(h,hit(sdSphere(p,add(hc,v3( 0.11f,-0.22f,0.66f)),0.04f),M_SCAR));
    // occhio destro anatomico ROSSO (a sinistra nel quadro), sinistro cicatrice
    float pulse=0.85f+0.3f*sinf(T*25.0f);
    h=hmin(h,hit(sdEllip(p,add(hc,v3(-0.20f,0.04f,0.46f)),v3(0.13f,0.11f,0.10f)),M_SCAR));
    h=hmin(h,hit(sdEllip(p,add(hc,v3( 0.20f,0.04f,0.46f)),v3(0.13f,0.11f,0.10f)),M_SCAR));
    h=hmin(h,hit(sdSphere(p,add(hc,v3(-0.20f,0.04f,0.52f)),0.08f*pulse),M_EYE_R));
    h=hmin(h,hit(sdEllip(p,add(hc,v3(0.20f,0.04f,0.50f)),v3(0.11f,0.028f,0.05f)),M_SCAR));
    h=hmin(h,hit(sdCapsule(p,add(hc,v3(0.13f,0.24f,0.50f)),add(hc,v3(0.28f,-0.06f,0.50f)),0.028f,0.028f),M_SCAR));
    // ciocche pelo spalle/testa (bounding)
    V3 fc=v3(gx,3.35f+gy,-0.15f);
    if(len(sub(p,fc))<1.55f){
      for(int i=0;i<14;i++){
        float a=i/14.0f*6.283f;
        float ca=cosf(a),sa=sinf(a);
        if(sa>0.75f) continue;
        V3 base=add(fc,v3(ca*0.72f,sa*0.55f,-0.10f));
        V3 tip=add(fc,v3(ca*1.02f,sa*0.80f-0.22f,-0.28f));
        h=hsmin(h,hit(sdCapsule(p,base,tip,0.16f,0.02f),M_FUR),0.09f);
      }
    } else {
      h=hmin(h,hit(len(sub(p,fc))-1.25f,M_FUR));
    }
  }
  return h;
}

static float stepf(float e,float x);
static float smoothstepf(float a,float b,float x);
static V3 albedo(int m,V3 p){
  float n=vnoise(mul(p,3.0f));
  switch(m){
    case M_SKIN:  return mixv(v3(0.16f,0.30f,0.42f),v3(0.38f,0.55f,0.66f),n); // grigio-blu squalo, via ciano
    case M_MANE:  { float st=vnoise(v3(p.x*22.0f,p.y*5.0f,p.z*22.0f)); return mixv(v3(0.62f,0.30f,0.03f),v3(1.10f,0.76f,0.18f),0.35f*n+0.65f*st); }
    case M_TUX:   return mixv(v3(0.03f,0.04f,0.10f),v3(0.10f,0.12f,0.24f),n);
    case M_SHIRT: return v3(0.92f,0.93f,0.97f);
    case M_TIE:   { float s=stepf(0.75f,fbm(mul(p,14.0f))); return mixv(v3(0.95f,0.62f,0.08f),v3(0.35f,0.18f,0.03f),s); }
    case M_EYE_A: return v3(1.0f,0.62f,0.10f);
    case M_GOLD:  return v3(1.05f,0.72f,0.12f);
    case M_MOUTH: return v3(0.32f,0.05f,0.10f);
    case M_TEETH: return v3(0.96f,0.94f,0.86f);
    case M_FUR:   { float st=vnoise(v3(p.x*20.0f,p.y*5.0f,p.z*20.0f)); return mixv(v3(0.05f,0.032f,0.026f),v3(0.26f,0.16f,0.105f),0.3f*n+0.7f*st); }
    case M_TAN:   return mixv(v3(0.42f,0.28f,0.19f),v3(0.62f,0.44f,0.31f),n);
    case M_EYE_R: return v3(1.2f,0.06f,0.04f);
    case M_SCAR:  return v3(0.16f,0.09f,0.08f);
    case M_FIN:   return mixv(v3(0.10f,0.22f,0.34f),v3(0.30f,0.48f,0.60f),n);
    case M_ROCK:  return mixv(v3(0.13f,0.10f,0.16f),v3(0.34f,0.26f,0.36f),n);
    case M_WATER: return mixv(v3(0.01f,0.30f,0.42f),v3(0.04f,0.62f,0.68f),fbm(v3(p.x*2.0f,T*3.0f,p.z*2.0f)));
    case M_LAVA:  return v3(1.2f,0.42f,0.05f);
    case M_CROWD: {
      float id=floorf(p.x/0.52f)+floorf((p.y-0.6f)/0.62f)*17.0f;
      float h1=hash3((int)id,3,9),h2=hash3((int)id,11,5);
      return mixv(v3(0.16f+0.5f*h1,0.14f+0.42f*h2,0.5f-0.32f*h1),v3(0.65f,0.32f,0.12f),0.25f*n);
    }
    case M_FLOOR: default: {
      float crack=fbm(v3(p.x*1.6f,0,p.z*1.6f));
      V3 base=mixv(v3(0.10f,0.08f,0.14f),v3(0.24f,0.19f,0.30f),n);
      float lava=smoothstepf(0.028f,0.0f,fabsf(crack-0.52f));
      float pulse=0.75f+0.45f*sinf(T*12.56f+crack*20.0f);
      return mixv(base,mul(v3(1.25f,0.45f,0.06f),pulse),lava);
    }
  }
}
static float stepf(float e,float x){ return x<e?0:1; }
static float smoothstepf(float a,float b,float x){
  float t=clampf((x-a)/(b-a),0,1); return t*t*(3-2*t);
}

static V3 calcNormal(V3 p){
  float e=0.012f;
  V3 n=v3(0,0,0);
  // tetraedro
  const float s[4][3]={{1,-1,-1},{-1,-1,1},{-1,1,-1},{1,1,1}};
  for(int i=0;i<4;i++){
    V3 d=v3(s[i][0],s[i][1],s[i][2]);
    n=add(n,mul(d,scene(add(p,mul(d,e))).d));
  }
  return norm(n);
}
static float softShadow(V3 ro,V3 rd,float k){
  float res=1.0f,t=0.06f;
  for(int i=0;i<12;i++){
    float d=scene(add(ro,mul(rd,t))).d;
    if(d<0.0015f) return 0.0f;
    res=fminf(res,k*d/t);
    t+=clampf(d,0.05f,0.45f);
    if(t>9.0f) break;
  }
  return clampf(res,0,1);
}
static float calcAO(V3 p,V3 n){
  float occ=0,sca=1;
  for(int i=0;i<4;i++){
    float hr=0.02f+0.11f*i;
    float d=scene(add(p,mul(n,hr))).d;
    occ+=(hr-d)*sca; sca*=0.82f;
  }
  return clampf(1-2.2f*occ,0,1);
}

static int FULL=1;
static V3 shade(V3 ro,V3 rd){
  float t=0.1f; Hit h=hit(1e5f,0);
  for(int i=0;i<48;i++){
    V3 p=add(ro,mul(rd,t));
    h=scene(p);
    if(h.d<0.0012f*t+0.0008f) break;
    t+=h.d*0.85f;
    if(t>26.0f) break;
  }
  // cielo tramonto viola + stelle + luna
  float skyT=clampf(rd.y*1.6f+0.35f,0,1);
  V3 sky=mixv(v3(0.85f,0.38f,0.22f),v3(0.10f,0.07f,0.32f),skyT);
  sky=mixv(sky,v3(0.98f,0.62f,0.25f),powf(fmaxf(0,1-fabsf(rd.y+0.02f)*3.0f),2.0f)*0.7f);
  float star=stepf(0.9985f,hash3((int)(rd.x*900),(int)(rd.y*900),(int)(rd.z*900)));
  sky=add(sky,mul(v3(1,1,1),star*skyT*0.8f));
  V3 moonDir=norm(v3(-0.30f,0.52f,-1));
  float md=dot(rd,moonDir);
  sky=add(sky,mul(v3(1.0f,0.92f,0.75f),smoothstepf(0.9993f,0.9997f,md)*1.4f+smoothstepf(0.985f,1.0f,md)*0.25f));
  float aur=smoothstepf(0.12f,0.45f,rd.y)*powf(0.5f+0.5f*sinf(rd.x*14.0f+rd.y*9.0f+T*3.0f),3.0f);
  sky=add(sky,mul(v3(0.10f,0.85f,0.55f),aur*0.35f));
  sky=add(sky,mul(v3(0.55f,0.20f,0.85f),aur*0.22f));
  if(t>26.0f||h.m==0) return sky;

  V3 p=add(ro,mul(rd,t));
  V3 n=calcNormal(p);
  V3 alb=albedo(h.m,p);
  if(FULL){
    // bump procedurale: perturba normale col gradiente del noise
    float e=0.03f, amp=(h.m==M_FUR||h.m==M_MANE)?0.95f:0.42f;
    float b0=vnoise(mul(p,9.0f));
    V3 g=v3(vnoise(mul(add(p,v3(e,0,0)),9.0f))-b0,
            vnoise(mul(add(p,v3(0,e,0)),9.0f))-b0,
            vnoise(mul(add(p,v3(0,0,e)),9.0f))-b0);
    n=norm(sub(n,mul(g,amp)));
  }
  V3 keyDir=norm(v3(-0.55f,0.85f,0.65f));       // key calda
  V3 fillDir=norm(v3(0.75f,0.35f,0.55f));       // fill viola
  V3 lavaDir=norm(v3(0,-0.4f,0.35f));           // rimbalzo lava dal basso
  float wrap=0.45f;
  float dif=clampf((dot(n,keyDir)+wrap)/(1+wrap),0,1);
  float fill=clampf(dot(n,fillDir),0,1);
  float lavaUp=clampf(dot(n,lavaDir),0,1);
  float sh=FULL? softShadow(add(p,mul(n,0.02f)),keyDir,10.0f):1.0f;
  float ao=FULL? calcAO(p,n):1.0f;
  V3 col=mul(alb,0.16f);                                            // ambient viola
  col=add(col,mul(v3(0.22f,0.16f,0.42f),0.22f*ao));                // cielo ambient
  col=add(col,mul(mulv(alb,v3(1.25f,1.02f,0.78f)),dif*dif*1.55f*sh*ao));
  col=add(col,mul(mulv(alb,v3(0.45f,0.32f,0.85f)),fill*0.42f*ao));
  col=add(col,mul(mulv(alb,v3(1.1f,0.42f,0.10f)),lavaUp*0.38f));    // glow lava
  // speculare + fresnel rim oro (sx) / rosso-viola (dx)
  V3 hv=norm(sub(keyDir,rd));
  float spec=powf(clampf(dot(n,hv),0,1),42.0f);
  float specAmt=(h.m==M_GOLD||h.m==M_TIE)?1.2f:(h.m==M_WATER?1.4f:0.35f);
  col=add(col,mul(v3(1.2f,1.05f,0.85f),spec*specAmt*sh));
  if(FULL){
    float fres=powf(1-clampf(dot(n,mul(rd,-1)),0,1),3.0f);
    V3 rimCol=p.x<0.1f? v3(1.15f,0.72f,0.18f):v3(0.95f,0.25f,0.45f);
    col=add(col,mul(rimCol,fres*0.55f));
    // SSS finta: luce che attraversa pelle/pelo
    float sss=powf(clampf(dot(rd,mul(keyDir,-1)),0,1),3.0f)*clampf(dot(n,keyDir)*0.5f+0.5f,0,1);
    if(h.m==M_SKIN||h.m==M_TAN||h.m==M_MANE) col=add(col,mul(alb,sss*0.7f));
  }
  // emissivi
  if(h.m==M_EYE_R) col=add(col,mul(v3(1.4f,0.08f,0.05f),1.6f+0.7f*sinf(T*25.0f)));
  if(h.m==M_EYE_A) col=add(col,mul(v3(1.0f,0.55f,0.08f),0.55f));
  if(h.m==M_LAVA)  col=add(col,mul(v3(1.25f,0.45f,0.06f),1.3f));
  if(h.m==M_GOLD)  col=add(col,mul(v3(0.55f,0.36f,0.05f),0.5f));
  // nebbia atmosferica viola
  float fog=1-expf(-0.014f*t);
  col=mixv(col,mixv(v3(0.42f,0.26f,0.48f),sky,0.5f),fog*0.75f);
  return col;
}

int main(int argc,char**argv){
  int W=360,H=640,frames=36;
  const char* outdir="frames";
  if(argc>1) frames=atoi(argv[1]);
  if(argc>2) FULL=atoi(argv[2]);
  if(argc>3) outdir=argv[3];
  if(argc>4){ W=atoi(argv[4]); H=(int)(W*16.0/9.0); }
  char cmd[512]; snprintf(cmd,sizeof cmd,"mkdir -p %s",outdir); system(cmd);
  for(int f=0;f<frames;f++){
    T=frames>1? (float)f/(frames-1):0.35f;
    unsigned char* img=malloc(W*H*3);
    // camera: push-in unico + arco leggero, soggetti grandi
    float push=mixf(8.6f,7.55f,T*T*(3-2*T));
    V3 ro=v3(mixf(-0.35f,0.25f,T),2.25f,push);
    V3 target=v3(0.05f,2.08f,0);
    V3 fw=norm(sub(target,ro));
    V3 right=norm(v3(-fw.z,0,fw.x));
    V3 up=v3(right.y*fw.z-right.z*fw.y,right.z*fw.x-right.x*fw.z,right.x*fw.y-right.y*fw.x);
    float fov=0.44f; // ~49 gradi verticali
    #pragma omp parallel for schedule(dynamic,8)
    for(int y=0;y<H;y++){
      for(int x=0;x<W;x++){
        V3 col=v3(0,0,0);
        // 2x2 supersampling solo in FULL (antialias vero)
        int SS=1;
        for(int sy=0;sy<SS;sy++)for(int sx=0;sx<SS;sx++){
          float u=((x+(sx+0.5f)/SS)/W*2-1)*(W/(float)H);
          float v=1-((y+(sy+0.5f)/SS)/H*2);
          V3 rd=norm(add(add(mul(right,u*fov),mul(up,v*fov)),fw));
          col=add(col,shade(ro,rd));
        }
        col=mul(col,1.0f/(SS*SS));
        // tonemap filmico + gamma
        col=v3(col.x/(col.x+0.85f),col.y/(col.y+0.85f),col.z/(col.z+0.85f));
        col=mul(col,1.35f);
        float vig=1-0.32f*(powf((x/(float)W-0.5f)*2,2)+powf((y/(float)H-0.5f)*2,2))*0.5f;
        col=mul(col,vig);
        img[(y*W+x)*3+0]=(unsigned char)(clampf(powf(clampf(col.x,0,1),0.62f),0,1)*255);
        img[(y*W+x)*3+1]=(unsigned char)(clampf(powf(clampf(col.y,0,1),0.62f),0,1)*255);
        img[(y*W+x)*3+2]=(unsigned char)(clampf(powf(clampf(col.z,0,1),0.62f),0,1)*255);
      }
    }
    char path[512]; snprintf(path,sizeof path,"%s/f%03d.ppm",outdir,f);
    FILE* fp=fopen(path,"wb");
    fprintf(fp,"P6\n%d %d\n255\n",W,H);
    fwrite(img,1,W*H*3,fp); fclose(fp); free(img);
    printf("frame %d/%d\n",f+1,frames); fflush(stdout);
  }
  return 0;
}
