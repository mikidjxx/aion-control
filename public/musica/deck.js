// Un piatto da DJ: legge il brano alla velocità voluta, anche all'indietro, con giri in ciclo e graffi.
class Deck extends AudioWorkletProcessor{
 constructor(){
  super();Object.assign(this,{l:null,r:null,pos:0,speed:0,rate:1,playing:false,loop:null,hold:null,old:0,fade:0,jump:null,said:0});
  this.port.onmessage=({data:m})=>{
   if(m.do==="load"){this.l=m.l;this.r=m.r;this.pos=0;this.speed=0;this.playing=false;this.loop=this.hold=this.jump=null}
   if(m.do==="play")this.playing=true;
   if(m.do==="stop")this.playing=false;
   if(m.do==="rate")this.rate=m.rate;
   if(m.do==="loop")this.loop=m.to>m.from?[m.from*sampleRate,m.to*sampleRate]:null;
   if(m.do==="hold")this.hold=m.pos==null?null:m.pos*sampleRate;
   if(m.do==="jump")this.jump={at:m.at??0,pos:m.pos*sampleRate,rate:m.rate,play:m.play};
   this.said=0;
  };
 }
 move(pos){this.old=this.pos;this.fade=256;this.pos=pos}
 read(a,p){
  const i=Math.floor(p),t=p-i;if(i<1||i+2>=a.length)return 0;
  const w=a[i-1],x=a[i],y=a[i+1],z=a[i+2],c=(y-w)/2,b=w-2.5*x+2*y-z/2,d=(z-w)/2+1.5*(x-y);
  return (((d*t+b)*t+c)*t+x)/32768;
 }
 process(_,[out]){
  if(!this.l)return true;
  const n=out[0].length,[l,r]=out;
  for(let i=0;i<n;i++){
   if(this.jump&&currentTime+i/sampleRate>=this.jump.at){const j=this.jump;this.jump=null;this.move(j.pos);if(j.rate)this.rate=j.rate;if(j.play){this.playing=true;this.speed=this.rate}}
   const want=this.hold!=null?Math.max(-8,Math.min(8,(this.hold-this.pos)/1500)):this.playing?this.rate:0;
   this.speed+=(want-this.speed)*(this.hold!=null?.004:this.playing?.003:.0006);
   if(!this.playing&&this.hold==null&&Math.abs(this.speed)<.002)this.speed=0;
   this.pos+=this.speed;
   if(this.loop&&this.hold==null&&this.speed>0&&this.pos>=this.loop[1]&&this.pos<this.loop[1]+4800)this.move(this.pos-(this.loop[1]-this.loop[0]));
   if(this.pos<0)this.pos=0;
   if(this.pos>=this.l.length){this.pos=this.l.length;if(this.playing){this.playing=false;this.said=0}}
   // Fermo significa silenzio: senza questo un campione resterebbe come un colpo nell'altoparlante.
   const g=Math.min(1,Math.abs(this.speed)*12);
   let a=this.read(this.l,this.pos),b=this.r?this.read(this.r,this.pos):a;
   if(this.fade){const k=this.fade/256;a=a*(1-k)+this.read(this.l,this.old)*k;b=b*(1-k)+(this.r?this.read(this.r,this.old):this.read(this.l,this.old))*k;this.old+=this.speed;this.fade--}
   l[i]=a*g;if(r)r[i]=b*g;
  }
  if(currentTime>=this.said){this.said=currentTime+.033;this.port.postMessage({pos:this.pos/sampleRate,at:currentTime+n/sampleRate,playing:this.playing,speed:this.speed})}
  return true;
 }
}
registerProcessor("aion-deck",Deck);
