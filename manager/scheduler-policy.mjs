export function scheduledSlot(time,now=Date.now(),slotMs=300000){
 if(!Number.isFinite(time)||!Number.isFinite(now)||time>now+30000||now-time>300000)return null;
 return Math.floor(time/slotMs);
}
