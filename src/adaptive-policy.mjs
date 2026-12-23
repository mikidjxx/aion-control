// Local deterministic learning; no paid inference or external writes.
const preferences={"Crypto Work":["githubissues","github","hackernews"],"Node & Network":["github","bitcoin","githubissues"],"Dust & Rewards":["githubissues","gdelt","hackernews"],"Test & Earn":["githubissues","pypi","hackernews"],"Survey Agent":["crossref","githubissues","hackernews"]};
export function specialize(agent,sources,history=[],slot=0){
 const pref=preferences[agent]??[];
 const stats=new Map(sources.map(s=>[s,{ok:0,fail:0}]));
 for(const row of history.slice(0,30)){try{const summary=typeof row.summary==="string"?JSON.parse(row.summary):row.summary;for(const x of summary?.sources??[]){const s=stats.get(x.source);if(s){if(x.ok)s.ok++;else s.fail++;}}}catch{}}
 const ranked=[...sources].sort((a,b)=>score(b)-score(a));
 function score(name){const s=stats.get(name);return (s.ok+1)/(s.ok+s.fail+2)+(pref.indexOf(name)<0?0:(3-pref.indexOf(name))*.04);}
 const explore=ranked.length?ranked[Math.floor(slot/5)%ranked.length]:null;
 return [...new Set([...ranked.slice(0,2),explore].filter(Boolean))].slice(0,3);
}
