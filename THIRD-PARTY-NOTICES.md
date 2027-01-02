# Third-party notices

This is under the MIT License (see [LICENSE](LICENSE)). It also holds the work of others.

## FreeHand

In the system prompt in `agent/profiles/full.md`, that how to work is left to the model and what to do when the task is done are adapted from [FreeHand](https://github.com/microsoft/freehand)'s, and so is the idea of a context file that the model edits.

    MIT License

    Copyright (c) Microsoft Corporation.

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

## CheapHand

The whole is [CheapHand](https://github.com/uhvesta/CheapHand), written again in another language, under the MIT License.

## opencode

The system prompt in `agent/profiles/guided.md` is [opencode](https://github.com/anomalyco/opencode)'s for GPT-6.2 (`packages/core/src/plugin/system-prompt/gpt-6.2.txt` at commit e4fab5ab) with few changes, and parts of `agent/profiles/full.md` go back to its base prompt at commit dc44f92d4ff646f13571b94385d4c7955c296205, Copyright (c) 2025 opencode, under the MIT License:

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

## Fonts

The window holds the fonts [Inter](https://github.com/rsms/inter) and [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono), under the SIL Open Font License 1.1 (see [OFL.txt](boxes/fonts/OFL.txt)). `scripts/fonts.py` took the joined letters (`calt`, `liga`, `clig`) out of them, and made `JetBrainsMono-Slanted.ttf` of the regular one by leaning its letters.

## review-base and knowledge-base

The page with a review (`review`) is that of [review-base](https://github.com/uhvesta/knowledge-base), by the authors of knowledge-base, under the Apache License 2.0 (see [LICENSE-APACHE](review/LICENSE-APACHE)). Its crates `review-base-app`, `review-query` and `knowledge-base-app` (`rb-app`, `rb-names` and `kb-app`) are written again here in Blood, and changed: the parts that Bloodcode doesn't show are left out. The readers of `rb-names` are the namespace `names.code` in `names`.

## tree-sitter

The colors of code are worked out with the C library [tree-sitter](https://github.com/tree-sitter/tree-sitter), Copyright (c) 2018 Max Brunsfeld, under the MIT License below, which is in the programs, and with the grammars in the folder `grammars` beside them. Each of these has its license in `grammars/licenses`.

`trees` is written after the C library [tree-sitter](https://github.com/tree-sitter/tree-sitter) 0.27.3, Copyright (c) 2018 Max Brunsfeld. Its tables (`trees/tables`) are those of the grammars [tree-sitter-go](https://github.com/tree-sitter/tree-sitter-go) 0.25.0, Copyright (c) 2014 Max Brunsfeld, [tree-sitter-rust](https://github.com/tree-sitter/tree-sitter-rust) 0.24.2, Copyright (c) 2017 Maxim Sokolov, [tree-sitter-python](https://github.com/tree-sitter/tree-sitter-python) 0.25.0, Copyright (c) 2016 Max Brunsfeld, and [tree-sitter-typescript](https://github.com/tree-sitter/tree-sitter-typescript) 0.23.2, Copyright (c) 2017 Max Brunsfeld, and `trees/scan.blood` is written after their scanners. All are under the MIT License:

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

## Icons

- `boxes/icons/octicon`: [Octicons](https://github.com/primer/octicons) 19.44.0, Copyright (c) GitHub Inc., under the MIT License (see [LICENSE](boxes/icons/octicon/LICENSE)).
- `boxes/icons/codicon`: Microsoft's [codicons](https://github.com/microsoft/vscode-codicons), under the Creative Commons Attribution 4.0 International License (see [NOTICE](boxes/icons/codicon/NOTICE)).
- `boxes/icons/seti`: the file icons of [seti-ui](https://github.com/jesseweed/seti-ui) as Visual Studio Code has them, under the MIT License (see [NOTICE](boxes/icons/seti/NOTICE)).
- `boxes/icons/plain`: knowledge-base's own, under the Apache License 2.0.
- `boxes/icons/desktop`: bloodcode's own.

`boxes/fonts/Icons.otf` is made of these by `scripts/icons.py`: the same outlines, as the letters of a font.

## langserve

`names` is built with [langserve](https://github.com/uhvesta/langserve) at commit e012f19551781403ec33d46b0bdbe0163b0e4495, by the owner of this repository. That repository has no licence file of its own yet.
