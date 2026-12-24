// Point 19 of the roadmap: is mining worth it? Income minus electricity, with dated public numbers.
// The home price is in euro and the income in dollars: they are compared one to one, which flatters mining while a euro is worth more than a dollar.
export const MINING=Object.freeze({read:"2026-12-23",homePower:.285,options:[
 {name:"Monero con un processore Ryzen 9 9950X",rate:25.5,unit:"kH/s",watts:170,income:.0222},
 {name:"Bitcoin con un Antminer S21 XP",rate:270,unit:"TH/s",watts:3645,income:.0222}]});
export function miningBalance({rate,watts,income},price=MINING.homePower){
 const kwh=watts*24/1000,earned=rate*income;
 return {earned,power:kwh*price,net:earned-kwh*price,breakEven:earned/kwh};
}
export const miningVerdict=(price=MINING.homePower)=>MINING.options.map(o=>({...o,...miningBalance(o,price)}));
