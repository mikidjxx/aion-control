# ModelScope 36h A10 — verifica per Mirko (2027-01-02, zero spend)

## Verdetto secco
**Le 36 ore esistono, ma per noi NON sono una via pubblicabile/commerciale dall'Italia.**
Non farci registrare Mirko/fratello/sorella aspettandoci hero pubblicabili. Al massimo
test interno se un account passasse davvero la verifica — e probabilmente non passa.

## Cosa è vero
- Notebook ModelScope (.cn): CPU 8 core/32GB gratis a lungo termine + **GPU A10 24GB
  VRAM, 36 ore una tantum** (non mensili, non si ricaricano), sessione max 10h,
  spegnimento dopo 1h di inattività, storage persistente 100GB su `/mnt/workspace`.
- **Niente carta** per la quota gratuita in sé.
- Bonus AMD 100h: iscrizioni chiuse 2026-12-31, non contarlo.

## I tre blocchi per l'Italia
1. **Account Alibaba Cloud CINA (aliyun.com), non internazionale.** Il binding richiede
   account cinese con real-name: telefono cinese + verifica via Alipay/documento cinese.
   L'account internazionale (alibabacloud.com, passaporto) è un sistema separato e
   **non si collega** a ModelScope .cn. Mirko dall'Italia non ha telefono/ID/Alipay
   mainland verificato → binding quasi certamente impossibile.
2. **Termini ModelScope .cn**: servizio pensato per utenti nella Cina continentale,
   disponibilità fuori non garantita; piattaforma dichiarata **non-commerciale**
   (studio/ricerca/condivisione), API-Inference esplicitamente non-commerciale/non-profit.
   Output AIGC con risorse gratis: co-proprietà/credito richiesto secondo FAQ.
   → Come Kaggle: **test interno sì, episodi pubblicabili/monetizzabili no.**
3. **Rete limitata nel Notebook**: download esterni (Hugging Face/GitHub) ristretti;
   i pesi vanno presi da ModelScope stesso. Dati personali/log conservati in Cina:
   niente segreti, token o file privati nel notebook.

## Distinzione che salva il piano
- **Wan 2.2 è Apache-2.0**: commerciale ok dall'Italia, senza restrizioni UE.
- Il blocco è il **compute gratuito ModelScope**, non il modello.
- Quindi questo pacchetto è pronto per qualunque GPU 24GB lecita: PC di Mirko
  (runner WebGPU/Comfy locale), EverXCloud se accettano, ZeroGPU al reset, Flow manuale.

## Pacchetto Wan pronto (questo zip)
- 4 keyframe input 720×1280 già verificati + 5 workflow ComfyUI API JSON adattati 24GB:
  Wan 2.2 I2V 14B FP8 (high+low noise, ~14,3GB/expert), UMT5 FP8, VAE wan_2.1,
  576×1024, 41–49 frame @16fps, steps 20, CFG 3.5, tiled VAE decode consigliato,
  offload text encoder in RAM (32GB bastano).
- Ordine sparo: morso → ruggito → slam → face-off → vittoria/breach.
- QA contact sheet dopo OGNI clip prima della successiva: identità Aion sinistra 2,6m
  1 dente oro cravatta gazzelle; rivale destra 4,2m occhio sinistro mancante solo
  destro rosso; esattamente 1 megalodonte; niente testo/duplicati; frozen 0%.
- Alternativa leggera se OOM: Wan 2.2 TI2V-5B (704×1280 nativo 24fps, entra comodo in
  24GB, qualità sotto il 14B) oppure 14B GGUF Q6/Q4.
- Stima prudente A10: clip 49 frame 576×1024 in minuti–decine di minuti a seconda di
  steps/offload; 36h basterebbero per decine di tentativi SE l'accesso fosse lecito.
  Non è una misura: mai bruciare quota senza prima CPU-setup completo (dipendenze e
  pesi scaricati su CPU gratis, GPU accesa solo per generare, spegnere subito dopo).

## Se Mirko vuole comunque provare (solo test interno)
1. Desktop, modelscope.cn → registrazione email/telefono.
2. My Notebook → "collega Alibaba Cloud": se chiede telefono cinese/Alipay/ID mainland
   → **stop**, non usare documenti altrui, non comprare account, niente trucchi.
3. Se per assurdo passa: setup su CPU, pesi Wan da ModelScope, GPU solo a generazione,
   output etichettato TEST INTERNO NON PUBBLICABILE, credito ModelScope se richiesto.
4. Mai carta, mai ricarica Alibaba, mai segreti nel notebook.

## Fonti (controllate 2027-01-02)
- https://www.modelscope.cn/ (Notebook, quota 36h)
- https://modelscope.cn/docs/agreements/terms.md (termini .cn)
- Tabella Mirko `Tabella_IA_generativa_e_potenza_di_calcolo__opzioni_gratuite_valide__1.xlsx`:
  ModelScope NON è nella lista valide (carta/Italia/commerciale) — coerente con questo verdetto.
  Wan 2.2 invece è in lista: Apache-2.0, Italia sì, commerciale sì.
