// Pure coordination core; no network, spending or wallet signing.
export const agents = Object.freeze(["crypto-work","dust-rewards","survey","test-earn","node-network"]);
export function nextAgent(now = Date.now()) {
  return agents[Math.floor(now / 300000) % agents.length];
}
export function rankJobs(jobs, history = [], now = Date.now()) {
  const seen = new Set();
  return jobs.filter(j => {
    if (!j.id || seen.has(j.id) || j.automationAllowed !== true ||
        j.authorized !== true || j.cost !== 0 || !j.source ||
        !Number.isFinite(j.rewardUsd) || j.rewardUsd <= 0 ||
        !Number.isFinite(j.minutes) || j.minutes <= 0 ||
        (j.expiresAt != null && j.expiresAt <= now) ||
        history.some(h => h.jobId === j.id && ["submitted","paid","in_progress"].includes(h.status))) return false;
    seen.add(j.id); return true;
  }).map(j => {
    const past = history.filter(h => h.source === j.source && ["paid","rejected"].includes(h.status));
    const paid = past.filter(h => h.status === "paid" && h.verified === true).length;
    return {...j, score: j.rewardUsd / j.minutes * (paid + 1) / (past.length + 2)};
  }).sort((a,b) => b.score-a.score || a.id.localeCompare(b.id));
}
export function verifiedRevenue(events) {
  const receipts = new Set();
  return events.reduce((sum,e) => {
    if (e.status !== "paid" || e.verified !== true || !e.receiptId ||
        receipts.has(e.receiptId) || !Number.isSafeInteger(e.usdMicros) || e.usdMicros <= 0) return sum;
    receipts.add(e.receiptId); return sum + e.usdMicros;
  },0);
}
