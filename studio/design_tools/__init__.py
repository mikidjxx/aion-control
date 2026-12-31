"""AION design tools: Design Studio, Photo Lab, Drafting.

Strumenti nostri, zero spesa, nessun account proprietario:
- design_studio: template/brand kit/formati social/magic resize
- photo_lab: livelli/maschere/ritocco/grading + bande toon, materiali, profondita'
- drafting: set tecnici in mm, vincoli, pianta/prospetto/isometrica, DXF/SVG/PNG

Guida italiana: docs/design-tools.md
"""
from . import design_studio, drafting, photo_lab

__all__ = ["design_studio", "photo_lab", "drafting"]
__version__ = "1.0.0"
