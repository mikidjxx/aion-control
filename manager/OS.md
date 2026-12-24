# AION OS

> Design note from before the first deployment. For what runs today see [docs/architettura.md](../docs/architettura.md).

Application-level cognitive runtime, not a bootable operating system. Candidate local vision engines: OpenCV, Tesseract, YOLO variants, Florence-2; audio: Whisper, Vosk, YAMNet, librosa. Review exact model licenses and hardware costs before activation. No weights or datasets installed. Perception is an adapter interface only; cannot recognize every sound or image. No identity recognition or continuous microphone/camera access. Quantum Logic currently uses bounded classical optimization. World Model accepts sourced records, not live research. Economy ranks estimates, not verified earnings. Boot connects D1 initialization, executor, observer and perception interfaces; other modules remain separately callable. Requires integration tests, persistent quotas, real providers, deployment, scheduler and permission controls.
