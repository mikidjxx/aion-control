import {roles} from "./swarm-factory.mjs";
import {guardianRoles} from "./guardian.mjs";
import {departmentRoles} from "./energy-funding.mjs";
const registry=new Map([...roles,...guardianRoles,...departmentRoles].map(r=>[r.id,r]));
export function identity(id){const r=registry.get(id);return r?{...r,permissions:["advisory"],externalExecutionAuthorized:false}:null;}
export function identities(){return [...registry.keys()].map(identity);}
