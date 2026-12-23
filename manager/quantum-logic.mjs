// Classical exact optimization for small workloads, not quantum computation.
export function optimize(items,budget){
 if(!Array.isArray(items)||items.length>18||!Number.isFinite(budget)||budget<0||items.some(x=>!Number.isFinite(x.cost)||x.cost<0||!Number.isFinite(x.value)))throw Error("Invalid optimization input");
 let best={value:0,cost:0,indices:[]};
 for(let mask=1;mask<2**items.length;mask++){
 let cost=0,value=0,indices=[];
 for(let i=0;i<items.length;i++)if(mask&(1<<i)){cost+=items[i].cost;value+=items[i].value;indices.push(i);}
 if(cost<=budget&&value>best.value)best={cost,value,indices};
 }return best;
}
