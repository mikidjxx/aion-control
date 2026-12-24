// Searches a proof for the AIONC contract: keccak256(abi.encode(challenge, miner, nonce)) <= target.
// Runs only while the test page asks for it. No network access, no wallet access.
const RC=new Int32Array([1,0,0x8082,0,0x808a,0x80000000,0x80008000,0x80000000,0x808b,0,0x80000001,0,0x80008081,0x80000000,0x8009,0x80000000,0x8a,0,0x88,0,0x80008009,0,0x8000000a,0,0x8000808b,0,0x8b,0x80000000,0x8089,0x80000000,0x8003,0x80000000,0x8002,0x80000000,0x80,0x80000000,0x800a,0,0x8000000a,0x80000000,0x80008081,0x80000000,0x8080,0x80000000,0x80000001,0,0x80008008,0x80000000]);
const PI=[10,7,11,17,18,3,5,16,8,21,24,4,15,23,19,13,12,2,20,14,22,9,6,1],ROT=[1,3,6,10,15,21,28,36,45,55,2,14,27,41,56,8,25,43,62,18,39,61,20,44];
const s=new Int32Array(50); // each 64-bit lane is [low, high]
// One Keccak round written out on local variables, which browsers run several times faster than array loops.
const permute=(()=>{
 const a=i=>'a'+i,rotate=(lo,hi,r)=>{
  const [l,h]=r<32?[lo,hi]:[hi,lo],n=r&31;
  return n?[`${l}<<${n}|${h}>>>${32-n}`,`${h}<<${n}|${l}>>>${32-n}`]:[l,h];
 };
 const all=Array.from({length:50},(_,i)=>i);
 let round='';
 for(let x=0;x<10;x++)round+=`const c${x}=${[0,10,20,30,40].map(y=>a(x+y)).join('^')};`;
 for(let x=0;x<10;x+=2){
  const p=(x+8)%10,n=(x+2)%10,[lo,hi]=rotate('c'+n,'c'+(n+1),1);
  round+=`const d${x}=c${p}^(${lo}),d${x+1}=c${p+1}^(${hi});`;
 }
 for(const i of all)round+=`a${i}^=d${i%10};`;
 round+='const b0=a0,b1=a1;';
 let from=1;
 for(let i=0;i<24;i++){
  const [lo,hi]=rotate(a(from*2),a(from*2+1),ROT[i]);
  round+=`const b${PI[i]*2}=${lo},b${PI[i]*2+1}=${hi};`;
  from=PI[i];
 }
 for(let y=0;y<50;y+=10)for(let x=0;x<10;x++)round+=`a${y+x}=b${y+x}^~b${y+(x+2)%10}&b${y+(x+4)%10};`;
 return Function('s','RC',`let ${all.map(i=>`a${i}=s[${i}]`).join(',')};for(let r=0;r<48;r+=2){${round}a0^=RC[r];a1^=RC[r+1]}${all.map(i=>`s[${i}]=a${i}`).join(';')}`);
})();
const swap=x=>(x<<24|(x&0xff00)<<8|x>>>8&0xff00|x>>>24)>>>0;
const words=hex=>hex.slice(2).padStart(64,'0').match(/.{8}/g).map(x=>swap(parseInt(x,16)));
function hash(block,counter){
 s.fill(0);for(let i=0;i<24;i++)s[i]=block[i];
 s[23]=swap(counter);s[24]=1;s[33]=0x80000000;
 permute(s,RC);
}
const digest=()=>BigInt('0x'+Array.from(s.subarray(0,8),x=>swap(x).toString(16).padStart(8,'0')).join(''));
onmessage=({data:{challenge,miner,target}})=>{
 const limit=BigInt(target),top=Number(limit>>224n);
 let prefix=crypto.getRandomValues(new Uint32Array(4)),counter=0;
 const block=()=>[...words(challenge),...words(miner),0,0,0,...Array.from(prefix,swap),0];
 let current=block();
 (function chunk(){
  const from=performance.now();let tried=0;
  while(performance.now()-from<250){
   for(let i=0;i<2000;i++,tried++){
    hash(current,counter);
    if(swap(s[0])<=top&&digest()<=limit){
     const nonce='0x'+[...prefix,counter].map(x=>x.toString(16).padStart(8,'0')).join('');
     postMessage({nonce,tried:tried+1});return;
    }
    if(++counter===4294967296){counter=0;prefix=crypto.getRandomValues(new Uint32Array(4));current=block()}
   }
  }
  postMessage({tried});setTimeout(chunk,0);
 })();
};
