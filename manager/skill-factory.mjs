import {evaluate} from "./evolution.mjs";
export function assessSkill({id,description,baseline,candidate,fixtureReviewed=false}){
 if(!fixtureReviewed||typeof id!=="string"||typeof description!=="string")return {status:"needs_review"};
 return {id,description,assessment:evaluate(baseline,candidate),executionAuthorized:false};
}
