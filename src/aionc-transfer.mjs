export async function transfer(db,{id,sender,recipient,units}){
 if(![id,sender,recipient].every(x=>typeof x==="string"&&/^[a-zA-Z0-9:_-]{1,128}$/.test(x))||sender===recipient||!Number.isSafeInteger(units)||units<=0)throw new Error("invalid transfer");
 const result=await db.prepare("INSERT INTO aionc_transfers(id,sender,recipient,units) VALUES(?,?,?,?)").bind(id,sender,recipient,units).run();
 return {recorded:result.meta?.changes===1,id,internalOnly:true};
}
