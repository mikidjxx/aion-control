// A public utility, not a language model. Only the fixed parameterless UUID endpoint is enabled.
export const AISENSE_URL="https://aisenseapi.com/services/v1/uuid";
export const validUUID=value=>typeof value==="string"&&/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(value);
export async function publicUUID({fetcher=fetch,signal}={}){
 const r=await fetcher(AISENSE_URL,{method:"GET",redirect:"error",signal,headers:{Accept:"application/json"}});
 if(!r.ok)throw Error("Provider unavailable: "+r.status);
 const value=(await r.json())?.uuid;
 if(!validUUID(value))throw Error("invalid_response");
 return value;
}
