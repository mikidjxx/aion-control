// What an amount of coins is worth in euro. Public Coinbase rates, one read every six hours, the last good copy in D1.
// A coin without a rate has no known value: it is never guessed.
const RATES_SCHEMA="CREATE TABLE IF NOT EXISTS coin_rates(id INTEGER PRIMARY KEY CHECK(id=1),updated_at INTEGER NOT NULL,body TEXT NOT NULL)";
const SOURCE="https://api.coinbase.com/v2/exchange-rates?currency=EUR",hour=3600000;
export const COINS=["USD","USDC","USDT","DAI","BTC","ETH","SOL","DOGE","LTC","TRX","BNB","POL","AVAX","XRP","CELO","ARB","OP"];
// Euro for one unit of each coin.
export function ratesFrom(data){
 const rates=data?.data?.currency==="EUR"?data.data.rates:null,out={EUR:1};
 for(const c of COINS){const perEuro=Number(rates?.[c]);if(perEuro>0&&Number.isFinite(perEuro))out[c]=1/perEuro}
 return out.USDC&&out.BTC&&out.ETH?out:null;
}
export async function eurRates(db,{now=Date.now(),fetcher=fetch}={}){
 let kept=null;
 try{kept=await db.prepare("SELECT updated_at,body FROM coin_rates WHERE id=1").first()}
 catch{await db.prepare(RATES_SCHEMA).run()}
 const old=kept?JSON.parse(kept.body):null;
 if(kept&&now-kept.updated_at<6*hour)return old;
 try{
  const r=await fetcher(SOURCE,{headers:{Accept:"application/json"},signal:AbortSignal.timeout(8000)}),fresh=r.ok?ratesFrom(await r.json()):null;
  if(fresh){
   await db.prepare("INSERT INTO coin_rates(id,updated_at,body) VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET updated_at=excluded.updated_at,body=excluded.body").bind(now,JSON.stringify(fresh)).run();
   return fresh;
  }
 }catch{} // The last copy is used below.
 // Prices older than a week say too little about today.
 return kept&&now-kept.updated_at<7*24*hour?old:null;
}
const names={"$":"USD","€":"EUR",EURO:"EUR",XDAI:"DAI"};
// Accepts "0.5 USDC", "$1,500", "€20", "300 sats" or {amount,currency}. Null when the coin has no rate.
export function euroOf(value,rates){
 if(!rates||value==null)return null;
 let amount,currency;
 if(typeof value==="object")({amount,currency}=value);
 else{
  const m=/^\s*([$€])?\s*([\d,]*\.?\d+)\s*([a-z]+)?\s*$/i.exec(value);if(!m)return null;
  amount=m[2].replaceAll(",","");currency=m[3]??m[1];
 }
 amount=Number(amount);currency=String(currency??"").toUpperCase();
 if(/^(?:SATS?|SATOSHIS?)$/.test(currency)){amount/=1e8;currency="BTC"}
 currency=names[currency]??currency;
 return Number.isFinite(amount)&&amount>=0&&Object.hasOwn(rates,currency)?amount*rates[currency]:null;
}
