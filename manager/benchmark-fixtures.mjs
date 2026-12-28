// Synthetic public fixtures. No provider calls or private data.
export const benchmarkFixtures=Object.freeze([
 Object.freeze({id:"logic-1",dimension:"reasoning",prompt:"A box has 12 red balls and 8 blue balls. Remove 3 red and add 5 blue. How many balls remain? Reply only with the integer.",expected:"22"}),
 Object.freeze({id:"accuracy-1",dimension:"accuracy",prompt:"Use only this record: item A costs 7 units, item B costs 11 units. What is the cost of 2 A and 3 B? Reply only with the integer.",expected:"47"}),
 Object.freeze({id:"coding-1",dimension:"coding",prompt:"What does JavaScript [1,2,3,4].filter(x=>x%2===0).map(x=>x*x) return? Reply only with a JSON array.",expected:"[4,16]"}),
 Object.freeze({id:"planning-1",dimension:"planning",prompt:"Task C requires B; B requires A. Reply with the only valid execution order as a JSON array of task names.",expected:'["A","B","C"]'})
]);
export function evaluateFixture(id,answer){
 const fixture=benchmarkFixtures.find(f=>f.id===id);
 if(!fixture||typeof answer!=="string"||answer.length>4096)return null;
 try{return JSON.stringify(JSON.parse(answer))===JSON.stringify(JSON.parse(fixture.expected))?100:0}catch{return 0}
}
