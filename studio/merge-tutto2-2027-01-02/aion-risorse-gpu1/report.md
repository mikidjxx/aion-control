# RisorseGPU1 — risorse gratuite online per risolvere la GPU (2027-01-02)

Zero spend, niente carta, nessuna candidatura inviata, nessun account creato.
Gate fail-closed in `proof.py`/`gate.json`: pubblicabile garantito solo se
niente carta + Italia ok + commerciale non vietato + quota pubblicata.

## Verdetto onesto
Non esiste una GPU gratuita continua commerciale senza carta. Lo stack legale
massimo oggi: **HF ZeroGPU hero (300s/giorno) + Google Flow manuale in AION
(~5 clip 8s/giorno) + Colab/Paperspace opportunisti non contati + candidature
HF Community Grant e Runpod Starter**. Kaggle/Databricks restano solo interni
(non commerciali). EverX evitato, Modal/AMD/Comfy esclusi per carta,
ModelScope escluso (real-name Cina, non commerciale), Hunyuan/MiniMax vietati UE.

## Novità rispetto alle ricerche precedenti
1. **Paperspace Gradient Free** — listino ufficiale mostra ancora "FREE GPU $0"
   (M4000 8GB, 8 vCPU, 30GB RAM, progetti pubblici, 5GB, auto-shutdown 12h),
   ma confronti recenti (dic 2026) non confermano disponibilità effettiva.
   Maxwell debole: niente Wan/LTX hero; utile al massimo per upscale/SAM leggeri
   e render Eevee vecchi. Progetti pubblici = niente asset privati. Da verificare
   live con login Mirko, stop se chiede carta. NON contata nel garantito.
2. **HF Community GPU Grant** — upgrade hardware gratuito per Space innovativo,
   richiesta da Settings/Hardware dello Space o discussione Community
   "Apply for a GPU community grant: Personal project". Importo/durata non
   pubblicati, selettiva, niente carta. È la candidatura più adatta ad AION
   (repo pubblico, demo cartoon). Testo pronto in `candidatura-hf-grant-en.md`,
   NON inviato: serve ok Mirko + Space demo funzionante.
3. **Runpod Startup Starter $1.000** — crediti 1 anno, raccolti <1M, niente VC
   richiesto; ma serve azienda vera con email su dominio aziendale, sito live,
   LinkedIn/social, workload GPU reale, nuovo cliente. Carta al riscatto non
   dichiarata sulla pagina: se la chiede, stop (regola Mirko). Candidatura solo
   se i requisiti aziendali sono veri, mai dichiarazioni inventate.
4. **NVIDIA Inception** — iscrizione gratuita, crediti cloud partner (importo non
   pubblicato), ma richiede società costituita <10 anni + sito. Futura, se Mirko
   costituisce AION-STUDIO. Alcuni crediti partner (Lambda) chiedono carta: saltarli.
5. **Databricks Free Edition** — GPU serverless limitata dopo verifica LinkedIn,
   quota non pubblicata, **non commerciale**: solo test interni, come Kaggle.
6. **Google Colab Free T4 16GB** — niente carta, sessione max 12h, quota GPU non
   pubblicata e non garantita; vietati bypass UI/SSH/multi-account per aggirare
   limiti. Uso lecito: notebook manuale singolo per Wan 5B quantizzato/upscale
   opportunista. NON contato nel garantito, mai automazione headless.

## Piano d'uso dentro AION
- Hero pubblicabili: ZeroGPU 231/300s (LTX ruggito + Wan morso) + Flow 5 clip.
- Volume: motore CPU/Godot + GPU-alt (TileReuse/LightVault/Temporal Vault).
- Opportunista: Colab manuale quando concede T4; Paperspace solo dopo verifica.
- Candidature con ok Mirko: HF Community Grant (prima), Runpod Starter (se
  requisiti aziendali veri). Inception solo dopo costituzione società.

## Fonti (lette 2027-01-02)
- https://freellmarena.com/blog/free-cloud-gpus-for-ai (26 dic 2026: solo
  Kaggle/Colab/ZeroGPU aperti a tutti senza carta/approvazione)
- https://fastero.com/blog/free-gpu (verifica 25 dic 2026)
- https://www.paperspace.com/pricing (FREE GPU $0)
- https://www.runpod.io/startup-program (Starter $1K, requisiti, scadenza 1 anno)
- https://www.nvidia.com/en-us/startups/ (Inception gratis, società costituita)
- https://docs.databricks.com/gcp/en/getting-started/free-edition-limitations
- ZeroGPU: 5 min/giorno account free, 48GB large, reset rolling 24h
  (docs HF riassunte in https://www.freeresources.io/resources/hugging-face)
