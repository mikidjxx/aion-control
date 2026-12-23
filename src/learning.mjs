// Online statistical learning, not self-modifying code.
export function rankSources(names,history){
 const stats=new Map(names.map(n=>[n,{ok:1,total:2}]));
 for(const run of history.slice(0,100)){let s;try{s=JSON.parse(run.summary)}catch{continue}
 for(const x of s?.sources??[]){const v=stats.get(x.source);if(v){v.total++;if(x.ok===true)v.ok++}}}
 return [...names].sort((a,b)=>{const x=stats.get(a),y=stats.get(b);return (y.ok/y.total+0.2/Math.sqrt(y.total))-(x.ok/x.total+0.2/Math.sqrt(x.total))});
}
