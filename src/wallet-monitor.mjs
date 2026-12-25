// Read-only monitoring; balances are not earnings.
import {aioncOn} from "./aionc-mint.mjs";
export async function walletSnapshot(env){
 const out=[];
 const baseTest=(async()=>{
 if(!aioncOn(env))return {network:'Base Sepolia',error:'AIONC in pausa'};
 const owner=env.AION_EVM_ADDRESS;
 if(!/^0x[0-9a-f]{40}$/i.test(owner))return {network:'Base Sepolia',error:'Conto non configurato'};
 const to='0x85374646Fad7B2F17809D6405269569d28357Cb8';
 try{
 const data='0x70a08231'+owner.slice(2).toLowerCase().padStart(64,'0');
 const r=await fetch('https://sepolia.base.org',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:1,method:'eth_call',params:[{to,data},'latest']}),signal:AbortSignal.timeout(7000)});
 const v=(await r.json()).result;
 if(!r.ok||!/^0x[0-9a-f]{64}$/i.test(v))throw Error();
 return {network:'Base Sepolia',unit:'AIONC',balance:BigInt(v).toString()};
 }catch{return {network:'Base Sepolia',error:'RPC non disponibile'}}
 })();
 if(env.AION_BTC_ADDRESS){try{
 const address=env.AION_BTC_ADDRESS;
 if(!/^(bc1[a-z0-9]{11,87}|[13][a-km-zA-HJ-NP-Z1-9]{25,34})$/.test(address))throw Error("Invalid BTC address");
 const r=await fetch("https://mempool.space/api/address/"+encodeURIComponent(address),{signal:AbortSignal.timeout(10000)});
 if(!r.ok)throw Error("BTC API "+r.status);
 const d=await r.json();out.push({network:"bitcoin",unit:"satoshi",confirmedBalance:String(d.chain_stats.funded_txo_sum-d.chain_stats.spent_txo_sum)});
 }catch{out.push({network:"bitcoin",error:"Saldo non disponibile"})}}
 if(env.AION_EVM_ADDRESS){
 const address=env.AION_EVM_ADDRESS;
 if(!/^0x[0-9a-fA-F]{40}$/.test(address))throw Error("Invalid EVM address");
 for(const [network,url] of [["ethereum","https://ethereum-rpc.publicnode.com"],["base","https://base-rpc.publicnode.com"]]){
 try{const r=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({jsonrpc:"2.0",id:1,method:"eth_getBalance",params:[address,"latest"]}),signal:AbortSignal.timeout(10000)});if(!r.ok)throw Error("RPC "+r.status);const d=await r.json();out.push({network,unit:"wei",balance:BigInt(d.result).toString()})}catch(e){out.push({network,error:String(e.message).slice(0,120)})}
 }
 }
 if(env.AION_SOL_ADDRESS){
 try{
 const address=env.AION_SOL_ADDRESS;
 if(!/^[1-9A-HJ-NP-Za-km-z]{32,44}$/.test(address))throw Error("Invalid Solana address format");
 const r=await fetch("https://api.mainnet-beta.solana.com",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({jsonrpc:"2.0",id:1,method:"getBalance",params:[address,{commitment:"finalized"}]}),signal:AbortSignal.timeout(10000)});
 if(!r.ok)throw Error("RPC "+r.status);
 const d=await r.json();if(!Number.isSafeInteger(d.result?.value)||d.result.value<0)throw Error("Invalid RPC balance");
 out.push({network:"solana",unit:"lamport",balance:String(d.result.value)});
 }catch(e){out.push({network:"solana",error:String(e.message).slice(0,120)})}
 }
 out.push(await baseTest);
 return {observedAt:new Date().toISOString(),balances:out,classification:"balance_only_not_earnings"};
}

