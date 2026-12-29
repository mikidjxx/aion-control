# Vendita automatica del controllo dei siti

`GET /api/site-check?url=...` (`src/paid-api.mjs`) vende ad altri programmi il primo esame di accessibilità, una chiamata alla volta, con il protocollo x402 versione 2. Prezzo: 0,02 USDC su Base. Spento finché `AION_PAID_API` non vale `true`.

1. Chi chiama senza pagare riceve il prezzo e l'indirizzo pubblico di Master (`AION_EVM_ADDRESS`).
2. Chi compra firma un trasferimento USDC verso quell'indirizzo. AION controlla importo, moneta, rete, destinatario e scadenza, poi chiede la verifica a PayAI (`facilitator.payai.network`).
3. AION legge la pagina. Se non è leggibile, il pagamento non parte.
4. PayAI invia il trasferimento e paga la commissione di rete. Solo allora AION consegna il risultato.
5. Il guadagno entra nel registro (`payments`) solo quando il trasferimento è visto su Base.

AION non ha chiavi private: può solo ricevere. Una firma compra un solo controllo (`api_sales`). PayAI dichiara 1.000 pagamenti gratuiti per indirizzo, senza account; dopo, le vendite si fermano e non viene addebitato nulla.

Una riga ferma su `settling` indica una chiamata interrotta durante il pagamento: controllare a mano l'indirizzo su Basescan.

