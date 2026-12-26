// Il brano in Ogg Opus: dieci volte più piccolo di un WAV, si legge ovunque. Il browser comprime, qui si impacchetta (RFC 3533 e 7845).
const TABLE=Uint32Array.from({length:256},(_,i)=>{let c=i<<24;for(let k=0;k<8;k++)c=c&0x80000000?c<<1^0x04c11db7:c<<1;return c>>>0});
const crc=b=>{let c=0;for(const x of b)c=(c<<8^TABLE[(c>>>24)^x])>>>0;return c};
export function ogg(packets,{skip=312,total,serial=0x41494f4e}){
 const text=s=>new TextEncoder().encode(s),head=new Uint8Array(19),v=new DataView(head.buffer);head.set(text("OpusHead"));head[8]=1;head[9]=2;v.setUint16(10,skip,true);v.setUint32(12,48000,true);
 const maker=text("AION"),tags=new Uint8Array(16+maker.length);tags.set(text("OpusTags"));new DataView(tags.buffer).setUint32(8,maker.length,true);tags.set(maker,12);
 const pages=[];let count=0;
 const page=(list,granule,flags)=>{
  const lace=list.flatMap(p=>[...Array(Math.floor(p.length/255)).fill(255),p.length%255]),out=new Uint8Array(27+lace.length+list.reduce((n,p)=>n+p.length,0)),d=new DataView(out.buffer);
  out.set(text("OggS"));out[5]=flags;d.setBigUint64(6,BigInt(granule),true);d.setUint32(14,serial,true);d.setUint32(18,count++,true);out[26]=lace.length;out.set(lace,27);
  let o=27+lace.length;for(const p of list){out.set(p,o);o+=p.length}d.setUint32(22,crc(out),true);pages.push(out);
 };
 page([head],0,2);page([tags],0,0);
 let list=[],slots=0,at=0;
 packets.forEach((p,i)=>{const need=Math.floor(p.data.length/255)+1;if(slots+need>250||list.length>=50){page(list,at,0);list=[];slots=0}list.push(p.data);slots+=need;at+=p.samples;if(i===packets.length-1)page(list,Math.min(at,total+skip),4)});
 const out=new Uint8Array(pages.reduce((n,p)=>n+p.length,0));let o=0;for(const p of pages){out.set(p,o);o+=p.length}return out;
}
export async function opus([l,r],bitrate=160000){
 const config={codec:"opus",sampleRate:48000,numberOfChannels:2,bitrate};
 if(typeof AudioEncoder==="undefined"||!(await AudioEncoder.isConfigSupported(config)).supported)return null;
 const packets=[];let skip=312,failed=null;
 const enc=new AudioEncoder({error:e=>{failed=e},output(chunk,meta){
  const h=meta?.decoderConfig?.description;if(h){const b=ArrayBuffer.isView(h)?new Uint8Array(h.buffer,h.byteOffset,h.byteLength):new Uint8Array(h);if(b.length>=12)skip=b[10]|b[11]<<8}
  const data=new Uint8Array(chunk.byteLength);chunk.copyTo(data);packets.push({data,samples:Math.round((chunk.duration??20000)*.048)});
 }});
 enc.configure(config);const size=48000;
 for(let i=0;i<l.length&&!failed;i+=size){const n=Math.min(size,l.length-i),data=new Float32Array(n*2);data.set(l.subarray(i,i+n));data.set(r.subarray(i,i+n),n);const a=new AudioData({format:"f32-planar",sampleRate:48000,numberOfFrames:n,numberOfChannels:2,timestamp:Math.round(i/.048),data});enc.encode(a);a.close()}
 await enc.flush();enc.close();if(failed||!packets.length)throw failed??Error("empty");
 return ogg(packets,{skip,total:l.length});
}
export const base64=b=>{let s="";for(let i=0;i<b.length;i+=32766)s+=btoa(String.fromCharCode(...b.subarray(i,i+32766)));return s};
