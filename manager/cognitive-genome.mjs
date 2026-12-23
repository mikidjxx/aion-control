import {roles} from "./swarm-factory.mjs";
export async function profiles(db){
 const r=await db.prepare("SELECT agent,skill,COUNT(*) n,SUM(success) wins FROM skill_outcomes GROUP BY agent,skill").all();
 return roles.map(role=>{
 const rows=r.results.filter(x=>x.agent===role.id&&x.skill===role.focus);
 const samples=rows.reduce((s,x)=>s+Number(x.n),0),wins=rows.reduce((s,x)=>s+Number(x.wins),0);
 return {...role,samples,wins,estimatedAccuracy:(wins+1)/(samples+2),status:samples<10?"insufficient_evidence":"observed"};
 });
}
export function selectTeam(profiles,group,{limit=4}={}){
 if(!Number.isInteger(limit)||limit<2||limit>10)throw Error("Invalid team size");
 const pool=profiles.filter(p=>p.group===group);
 const rank=(a,b)=>b.estimatedAccuracy-a.estimatedAccuracy||a.samples-b.samples||a.id.localeCompare(b.id);
 const research=pool.filter(p=>p.stage==="research").sort(rank),review=pool.filter(p=>p.stage==="review").sort(rank);
 const team=[];while(team.length<limit&&(research.length||review.length)){if(research.length)team.push(research.shift());if(team.length<limit&&review.length)team.push(review.shift());}
 return team;
}
export function curriculum(profiles){
 return profiles.filter(p=>p.samples<10||p.estimatedAccuracy<0.7).map(p=>({agent:p.id,skill:p.focus,objective:p.samples<10?"collect_reviewed_examples":"practice_on_reviewed_fixtures",automaticTraining:false}));
}
