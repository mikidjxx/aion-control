// Fixed-width I/O pool. Keep callers' order and serialize aliases of the same provider.
export async function scanGroups(names,groupOf,lookup,{width=3,spacing=1100,sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms))}={}){
 const groups=new Map(),output=new Array(names.length);
 for(const [index,name] of names.entries()){
  const key=groupOf(name);
  if(!groups.has(key))groups.set(key,[]);
  groups.get(key).push({index,name});
 }
 const pending=groups.values();
 async function run(){
  for(const group of pending){
   let wait=false;
   for(const {name,index} of group){
    if(wait)await sleep(spacing);
    try{output[index]=await lookup(name)}
    catch(e){output[index]={name,error:String(e?.message??e).slice(0,160)}}
    wait=!!output[index]?.data;
   }
  }
 }
 const workers=Math.min(groups.size,Math.max(1,Math.min(3,Math.floor(width)||1)));
 await Promise.all(Array.from({length:workers},run));
 return output;
}
