// Classify claims in public text only. Never send a wallet or count a payout.
export function poolReview(text){
 const s=String(text).slice(0,6000).toLowerCase();
 const blockers=[
  ["testnet",/\b(testnet|sepolia|devnet|amoy|holesky|hoodi)\b/],
  ["wallet_access",/seed phrase|private key|connect (?:your )?wallet|sign (?:a |the )?(?:message|transaction)/],
  ["funds_required",/minimum (?:rent-exempt )?balance|deposit required|send (?:us )?\d|upfront fee|must stake/],
  ["gas_only",/only for gas|need gas to operate|gas fees only/],
  ["miner_required",/\b(stratum|hashrate|asic|miner|mining pool)\b/],
  ["human_check",/\b(?:hcaptcha|recaptcha|captcha|turnstile|kyc)\b/]
 ].filter(([,re])=>re.test(s)).map(([name])=>name);
 const claim=/wallet address only|only (?:your |a )?(?:public )?(?:wallet )?address|solo (?:il )?(?:wallet|indirizzo)/.test(s);
 return {status:blockers.length?"requirements_detected":claim?"address_claim_unverified":"unknown",blockers,autoClaim:false,credited:false};
}
