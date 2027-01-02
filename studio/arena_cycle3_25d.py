"""Ciclo 3 (5 agenti + 2 qualita video): invarianti arena e coda login.

Merge raggruppato ogni circa 5 task (regola Mirko). Login rinviati in coda:
nessun account creato, nessuna quota bruciata, zero spend, niente YouTube direct.
Gap onesto: specifiche/gate/QA misurati e frame v004 vero, non ancora film-3D.
"""

ARENA_DIAMETER_M = 42.0
ARENA_SCALE = 0.23333
AION_HEIGHT_M = 2.6
RIVAL_HEIGHT_M = 4.2
SCALE_RATIO = round(RIVAL_HEIGHT_M / AION_HEIGHT_M, 3)  # 1.615
MEGALODON_COUNT = 1
AION_SIDE = "left"
RIVAL_SIDE = "right"
RIVAL_RED_EYE = "right_only"  # sinistro mancante/cicatrice, mai rosso
AION_GOLD_TEETH = 1
MAX_FLASH_PER_SECOND = 3
FG_OCCLUSION_MAX = 0.18

# Coda login rinviati da Mirko (2027-01-02): da fare dopo, insieme, passo passo.
LOGIN_QUEUE = [
    "Comfy Cloud Google login: 5 run Wan gratis, ordine morso>ruggito>slam>face-off>vittoria, QA dopo ogni run",
    "EverXCloud Design Partner: candidatura pronta, selezione manuale",
    "Inferless $30 senza carta",
    "AMD Developer $100 MI300X, scadenza 30 giorni dall'attivazione",
    "Nebius $25 solo test/prototipi",
    "Lightning AI verifica telefono, niente carta",
    "Kaggle fratello/sorella verifica telefono",
    "Google Flow manuale hero clip",
    "Runner PC: binding D1/R2 e benchmark GPU dopo login",
]

CYCLE3_DELIVERABLES = [
    "lookdev v004/v005 materiali shell fur normal rim",
    "driving video Godot 8 shot + export shot3 beauty/id/depth",
    "poteri su frame v003/v004",
    "acting pose/shapekey brow-mane/eyelid-jaw/mani/bone dito grip IK",
    "qualita2 acting peso contatto",
    "runner PC WebGPU patch store D1/KV checklist D1/R2",
    "arena v004 pulizia mesh frame shot2/shot6 gate px",
]

def invariants_ok():
    return (
        MEGALODON_COUNT == 1
        and AION_GOLD_TEETH == 1
        and RIVAL_RED_EYE == "right_only"
        and abs(SCALE_RATIO - 1.615) < 0.001
        and AION_SIDE != RIVAL_SIDE
    )
