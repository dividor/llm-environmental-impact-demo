# Third-party notices

The repository's code is MIT licensed. See [LICENSE](LICENSE).

## EcoLogits

Every figure on the page is computed by [EcoLogits](https://github.com/mlco2/ecologits), Copyright (c) GenAI
Impact and Data For Good contributors, [MPL-2.0](https://github.com/mlco2/ecologits/blob/main/LICENSE). EcoLogits
is installed as a dependency and is not copied into this repository. The page links each figure to the place in
EcoLogits' documentation or files where it can be checked. The page is independent: it is not affiliated with
EcoLogits or endorsed by it.

## Fonts

The page embeds Open Sans and Poppins, both under the SIL Open Font License 1.1. The font files and their license
texts are in [assets/fonts/](assets/fonts/).

## Other Python packages

The build uses [tiktoken](https://github.com/openai/tiktoken) (MIT) to count the tokens of each example answer,
[Babel](https://github.com/python-babel/babel) (BSD-3-Clause) for country names and time zones from Unicode's CLDR
data, and [Requests](https://github.com/psf/requests) (Apache-2.0) to fetch the pages the source checker reads.
None is copied into this repository.

## Quality checks

The structure of the quality checks and the complexity gate (`scripts/quality/code_metrics.py`) were adapted from
[dividor/tiered-taxonomy-tagging](https://github.com/dividor/tiered-taxonomy-tagging), Copyright (c) 2026 Dividor,
MIT.

## Sources the page cites

The page gives figures from published sources, such as token counts from model makers' pages and everyday
comparisons from public agencies, each with a link to where it was read. It quotes no more than the figure. The
example answers shown for each task and the drawing of a banana were made for this page.

This file is an attribution and scope note, not a substitute for those licenses.
