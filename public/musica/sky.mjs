// La città è lo spettro: ogni palazzo è una fascia di frequenze, dai bassi a sinistra agli acuti a destra.
// La lanterna sopra il tetto segna il picco e scende piano; il tram percorre le quattro battute del giro.
const COLORS=["#ff7a8c","#ff8f62","#ffad42","#ffc35c","#94cc52","#45cbb8","#58a6ff","#a988ff"],COUNT=26;
const levels=new Float32Array(COUNT),tops=new Float32Array(COUNT);
export function drawSky(canvas,{analyser,rate,beat,loop,still}){
 const ratio=Math.min(2,devicePixelRatio||1),w=canvas.clientWidth,h=canvas.clientHeight;if(!w)return;
 if(canvas.width!==Math.round(w*ratio)){canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio)}
 const g=canvas.getContext("2d");g.setTransform(ratio,0,0,ratio,0,0);
 const sky=g.createLinearGradient(0,0,0,h);sky.addColorStop(0,"#1c0f3d");sky.addColorStop(.62,"#5a2b6e");sky.addColorStop(1,"#c4566b");g.fillStyle=sky;g.fillRect(0,0,w,h);
 const pulse=beat==null||still?0:Math.exp(-(beat%1)*4);
 g.fillStyle="#ffe9bd";g.beginPath();g.arc(w-64,48,26+pulse*4,0,7);g.fill();g.fillStyle="#4a2363";g.beginPath();g.arc(w-53,42,22+pulse*3,0,7);g.fill();
 g.fillStyle="#ffe9bd88";for(let i=0;i<22;i++)g.fillRect((i*137.5)%w,(i*53)%(h*.42),1.6,1.6);
 let data=null;if(analyser){data=new Uint8Array(analyser.frequencyBinCount);analyser.getByteFrequencyData(data)}
 const ground=h-26,step=w/COUNT,room=ground-34;
 for(let i=0;i<COUNT;i++){
  let v=0;
  if(data){const from=30*(15000/30)**(i/COUNT),to=30*(15000/30)**((i+1)/COUNT),width=rate/2/data.length,a=Math.floor(from/width),z=Math.max(a+1,Math.ceil(to/width));for(let k=a;k<z;k++)v=Math.max(v,data[k]);v=Math.max(0,v/255-.25+i*.006)/.75}
  levels[i]=Math.max(v,levels[i]*.86);tops[i]=Math.max(levels[i],tops[i]-.006);
  const x=i*step+1.5,b=step-3,rest=14+(i*37)%23,tall=rest+levels[i]*(room-rest),y=ground-tall,color=COLORS[Math.floor(i*COLORS.length/COUNT)];
  g.fillStyle="#150b2c";g.strokeStyle=levels[i]>.03?color:"#43356f";g.lineWidth=1.5;g.beginPath();
  if(i%3===1){g.moveTo(x,ground);g.lineTo(x,y);g.lineTo(x+b/2,y-Math.min(8,b/2));g.lineTo(x+b,y);g.lineTo(x+b,ground)}else g.rect(x,y,b,tall);
  g.fill();g.stroke();
  const cols=b>22?3:2,cell=b/(cols*2+1);
  for(let r=0;r*9+6<tall-4;r++)for(let c=0;c<cols;c++){const lit=levels[i]>.03||(i*7+r*5+c*3)%6===0;g.fillStyle=levels[i]>.03?color:lit?"#ffc35c66":"#2a1a4d";g.globalAlpha=levels[i]>.03?.35+.65*((i+r+c)%3)/2:1;g.fillRect(x+cell*(1+c*2),y+6+r*9,cell,4.5)}
  g.globalAlpha=1;
  if(tops[i]>.04){const ty=ground-(rest+tops[i]*(room-rest))-13;g.fillStyle="#ffc35c44";g.beginPath();g.arc(x+b/2,ty,7+pulse*2,0,7);g.fill();g.fillStyle="#ffc35c";g.beginPath();g.ellipse(x+b/2,ty,3.4,4.6,0,0,7);g.fill()}
 }
 g.fillStyle="#150b2c";g.fillRect(0,ground,w,26);g.fillStyle="#ffc35c55";for(let i=1;i<4;i++)g.fillRect(w*i/4-1,ground+4,2,16);
 if(loop!=null){const x=loop*(w+60)-60;g.fillStyle="#1c6f78";g.strokeStyle="#0a0618";g.lineWidth=2;g.beginPath();g.roundRect(x,ground+3,60,17,6);g.fill();g.stroke();g.fillStyle="#ffe3a3";for(let i=0;i<4;i++)g.fillRect(x+7+i*13,ground+7,8,6);g.fillStyle="#ffc35c";g.fillRect(x+57,ground+13,4,3)}
}
