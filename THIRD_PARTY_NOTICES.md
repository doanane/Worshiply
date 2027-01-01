# Third-party notices

The Worshiply source code is under the MIT licence (see `LICENSE`). The parts
below belong to other people and keep their own terms.

## Content

| What | Terms |
|---|---|
| **Song lyrics** (`data/library/songs.jsonl.gz`, `data/catalog/gospel.csv`, and anything found with the Online tab) | Written and owned by their authors and publishers. They are **not** covered by the MIT licence and are not given away by this project. A church needs its own permission to project or livestream them, such as a CCLI licence. |
| **Seed songs** (`data/seed/`) | Traditional hymns in the public domain. |
| **Bible translations** that come with the app (King James Version, Bible in Basic English) | Public domain. Other translations you add yourself keep their own copyright. |
| **Background pictures and videos** (`data/backgrounds/`) | See the note on the project page. Do not reuse them outside Worshiply without checking. |

## Fonts

- **Noto Sans** (`frontend/fonts/`): SIL Open Font License 1.1. The licence text is in `frontend/fonts/OFL.txt`.
- **Inter** and **Sora** (website and video only): SIL Open Font License 1.1.

## Software that Worshiply uses

Worshiply is built on open-source software. Each package keeps its own licence,
which comes with the package.

| Package | Licence |
|---|---|
| FastAPI, Starlette, Uvicorn, httpx, websockets | MIT / BSD |
| Pydantic | MIT |
| RapidFuzz | MIT |
| Pillow | HPND (MIT-style) |
| NumPy | BSD-3-Clause |
| NDI runtime (ndi-python) | NDI SDK licence. NDI® is a registered trademark of Vizrt Group. |
| ONNX Runtime | MIT |
| faster-whisper, CTranslate2 | MIT |
| OpenAI Whisper model (`data/models/whisper-base`) | MIT |
| PyAV (`av`) | BSD-3-Clause |
| segno | BSD-3-Clause |
| PyYAML | MIT |
| React, React DOM | MIT |
| Tailwind CSS, Vite | MIT |

This table is a summary. For exact versions and licence texts, see each
package's own distribution.
