# Native integration provenance

`md.ld`, `sh2.ld`, the worker structure and Main bus/view/CD service are adapted
from md-cartram v0.2.0-alpha, commit
`f758eb287d0a7156dfca3b956ac02b618419d95f`, examples/native.
The builder copies the pinned R3 startup, header, boot verifier, font and display
sources into ignored build directories. It verifies the normalized R3 hash.
No SEGA security or original Tombi asset bytes are included in these sources.

The linked Mega-CD module retains the additional upstream ISC notices in
`reference/md-cartram/LICENSES/Artmeier-ISC.txt`; see the pinned upstream NOTICE.md.

MIT License

Copyright (c) 2026 Richard Bernt

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
