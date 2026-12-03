# Voice-model source acknowledgements

Recorded December 3, 2026 for the private Volt-TTS trial candidate. This file
records source attribution and required deployment handling; it does not replace
upstream license texts or turn a model-selection result into a release approval.
No source corpus, third-party voice profile or model tensor is redistributed here.

| Component/source | Attribution and evidence | Deployment handling |
| --- | --- | --- |
| Volt-TTS | OpenArcane; [pinned model card](https://huggingface.co/openarcane/Volt-TTS/blob/57319e57c7dd9643e82e8021668c8e1aaec1187c/README.md), Apache-2.0 | Keep model card and source/revision records; record modifications if any |
| Qwen3-TTS base/runtime/codec | Qwen team, Alibaba; [runtime LICENSE](https://github.com/QwenLM/Qwen3-TTS/blob/022e286b98fbec7e1e916cb940cdf532cd9f488e/LICENSE), [base card](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base/blob/fd4b254389122332181a7c3db7f27e918eec64e3/README.md) | Preserve Apache-2.0 text, copyrights and applicable notices; do not imply endorsement |
| OpenArcane normalizer | OpenArcane contributors; [LICENSE](https://github.com/openarcane-ai/openarcane/blob/82616c391228a892485128b5ce3b92075f5cde85/LICENSE) and [NOTICE](https://github.com/openarcane-ai/openarcane/blob/82616c391228a892485128b5ce3b92075f5cde85/NOTICE) | Preserve Apache-2.0 and the complete Unicode License v3 notice if included; do not automatically normalize verified scripture without checking text preservation |
| Rasa | AI4Bharat; Praveen Srinivasa Varadhan, Ashwin Sankar, Giri Raju, Mitesh M. Khapra; INTERSPEECH 2024; [official dataset card](https://huggingface.co/datasets/ai4bharat/Rasa), CC BY 4.0 | Retain author/source/license attribution. Dataset access is separately gated; inference does not require downloading it |
| SYSPIN | SPIRE Lab, Indian Institute of Science, Bengaluru; [official terms](https://ee.iisc.ac.in/limmitsdataset/SYSPIN-Dataset-Terms.pdf), CC BY 4.0 with dataset access terms | Retain IISc identification, source and license link, warranty notice and modification history where applicable; no endorsement claim. No dataset account information or agreement submitted |
| LibriTTS-R | Yuma Koizumi and coauthors, LibriTTS-R: A Restored Multi-Speaker Text-to-Speech Corpus (2023); [OpenSLR 141](https://www.openslr.org/141/), CC BY 4.0 | Retain source/license attribution and citation; do not download the training corpus for inference |

CC BY 4.0 source license: <https://creativecommons.org/licenses/by/4.0/>.
Apache-2.0 text: <https://www.apache.org/licenses/LICENSE-2.0>.
The SYSPIN terms were read through indexed primary PDF retrieval when direct
HTTP retrieval failed. Rasa and LibriTTS-R evidence came from their official
source pages. This records the published provenance, not an independent audit
of every training recording or historical training operation.

For the deployed environment, retain each actual package LICENSE/NOTICE/COPYING,
including native libraries bundled in wheels. SoundFile's Python license does
not replace the LGPL-2.1 notice for its bundled libsndfile. Record PyTorch,
TorchAudio, ONNX Runtime and any separately installed SoX/FFmpeg/CUDA components
in the checkpoint 3 environment inventory. If distributing a container or
modified software later, assess its redistribution/source obligations before
distribution; this checkpoint distributes neither.

All original owner audio, transcripts, reference excerpts, speaker embeddings and
profiles remain private. Training-dataset credits do not authorize using their
speakers as this channel's narrator. Public outputs remain held until model
runtime, owner-voice identity, pronunciation, scripture and media-rights gates pass.
