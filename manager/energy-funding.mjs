import {energyRoles,assessResources,energyBudget} from "./energy.mjs";
import {fundingRoles,assessFunding,fundingBudget} from "./funding.mjs";
export const departmentRoles=[...energyRoles,...fundingRoles];
export function planSustainability({resources=[],opportunities=[],ledger,measurement,now=Date.now()}={}){
 return {roles:departmentRoles.length,resources:assessResources(resources),funding:assessFunding(opportunities,now),budget:ledger?fundingBudget(ledger):null,energy:measurement?energyBudget(measurement):null,mode:"advisory",externalExecutionAuthorized:false};
}
