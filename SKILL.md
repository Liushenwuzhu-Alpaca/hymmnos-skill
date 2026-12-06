---
name: hymmnos
description: Translate, compose, analyze, and look up vocabulary in Hymmnos (ヒュムノス語 / 塔语 / 休姆诺斯), the emotion-encoded constructed language from Ar tonelico (魔塔大陆 / アルトネリコ). Use whenever the user mentions Hymmnos, Hymnos, Reyvateil or Song Magic (诗魔法) lyrics, EXEC_ or METHOD_ songs, emotion sounds (想音, e.g. "Was yea ra"), Pastalie emotion verbs/vowels (感音動詞 / 想母音), Binasphere Chorus (班氏吟唱), pact spell lines, Ar Ciela, Carmena Foreluna, or asks to translate, compose, decode, or learn this language.
---

# Hymmnos Language

Hymmnos (ヒュムノス語) encodes speaker emotion directly into grammar and morphology rather than tone of voice. Because the emotional layer frames every clause, always identify the sentence type and decode its emotional encoding before translating or composing.

## Route by Sentence Type

Identify which sentence type applies, then read only the matching grammar reference:

1. **Emotion Sound sentence (想音句)** — Standard Hymmnos (`EXEC_` songs), starting with a 3-word emotion prefix (`[intensity] [emotion] [desirability]`, e.g., `Was yea ra chs hymmnos mea`). Read [references/grammar-standard.md](references/grammar-standard.md).
2. **Emotion Verb sentence (感音句)** — Neopact Pastalie (`METHOD_` songs), embedding uppercase emotion vowels into dotted verb templates and terminating with `/.`, `!`, or `?` (e.g., `hEmmErYE/.`). Read [references/grammar-pastalie.md](references/grammar-pastalie.md).
3. **Binasphere Chorus (班氏吟唱句)** — Two lyric lines interleaved by a binary mask (`=>`, `EXEC hymme 2x1/0>>`). Read [references/grammar-advanced.md](references/grammar-advanced.md).
4. **Emotionless sentence** — Standard SVO clause without an Emotion Sound (narrative passages; not processed by Towers). Read [references/grammar-standard.md](references/grammar-standard.md) for pronouns, particles, negation, and passive rules.

For pact spell lines, Hymmnos Binary, Carmena Foreluna, or Ar Ciela, read [references/grammar-advanced.md](references/grammar-advanced.md). For dialects, song title tags, writing system, servers, or lore, read [references/culture.md](references/culture.md).

## Vocabulary Lookup

Use `scripts/lookup.py` as the primary lookup path across the full 1,335-entry lexicon (`references/lexicon-full.json`). Running the script keeps the 408 KB JSON out of context and returns `meaning_en`, `meaning_cn`, `meaning_ja`, pronunciation, word class, and dialect in one step.

- **Batch word lookup** (pass all tokens of a sentence at once; automatically decodes Pastalie emotion vowels, `-eh`/`-aye`/`-za` suffixes, `x.`, and noun prefixes like `Agasar_chroche`):
  ```bash
  python3 scripts/lookup.py Was yea ra chs hymmnos mea hEmmErYE/. xE
  ```
- **Reverse lookup** from English, Chinese, or Japanese (filter with `--lang en|cn|ja`, `--dialect`, `--class`, `--limit`):
  ```bash
  python3 scripts/lookup.py -m sing --dialect Pastalie
  python3 scripts/lookup.py -m 孤独 --lang cn
  python3 scripts/lookup.py -m 歌う --lang ja
  ```
- Quote shell metacharacters when querying symbol entries such as `'/.'`, `'<-x'`, or `'Xc='`.
- Browse [references/lexicon.md](references/lexicon.md) when you want a categorized overview of core high-frequency words and Pastalie templates (English glosses; use `scripts/lookup.py` for full trilingual meanings and pronunciation).
- If a rare song-lyric token returns `NOT_FOUND`, search [references/wiki-unofficial-vocab-zh.txt](references/wiki-unofficial-vocab-zh.txt) with `grep`/`rg` rather than reading the whole file.

## Workflows

### Translating Hymmnos (to EN / ZH / JA)

1. Classify the sentence type and read its grammar reference.
2. Batch-lookup all tokens with `scripts/lookup.py` so every gloss, word class, and Pastalie template is verified.
3. Parse the emotion layer first (3-word Emotion Sound in Standard, or Emotion Vowels and `x.` in Pastalie) — this fixes speaker perspective and mood.
4. Analyze syntax against the grammar reference: self-type vs. non-self-type (`rre`), negation scope (`na`/`zz`), passive (`re`/`-eh`), possession, and particles.
5. Render into the target language using `meaning_en`, `meaning_cn`, or `meaning_ja` directly from `scripts/lookup.py`. Because Hymmnos idioms and phonetics are Japanese-rooted, cross-check `meaning_ja` when polishing Chinese or Japanese lyric translations.
6. Apply cross-linguistic nuance: Hymmnos has no grammatical tense or plural markers (infer from context), and the overused default desirability word `ra` is usually absorbed into natural phrasing rather than translated literally. Consult [references/examples.md](references/examples.md) when translating full song passages.

### Composing Hymmnos (from EN / ZH / JA)

1. Choose the dialect — Standard (`EXEC_` style) or Pastalie (`METHOD_` style) — and read its grammar reference.
2. Design the emotional frame first: select a 3-word Emotion Sound (Standard) or target emotion vowels for template bank slots (Pastalie).
3. Reverse-lookup candidate verbs, nouns, adjectives, and particles with `scripts/lookup.py -m <concept>` (use `--dialect` when keeping a passage dialect-consistent).
4. Assemble the clause strictly per the loaded grammar rules (word order, subject `rre` or subject-form pronouns, negation placement, Pastalie slot priority and terminator `/.`, `!`, or `?`).
5. Back-verify every composed token with `scripts/lookup.py` to confirm real attested words and exact Pastalie template skeletons.

## Output & Completion Criteria

Finish a translation, composition, or grammar-analysis response only when every check below holds:

- **Zero unverified vocabulary**: every non-trivial Hymmnos word and Pastalie template has been verified via `scripts/lookup.py` or [references/lexicon.md](references/lexicon.md). When a concept has no attested Hymmnos word, state the gap explicitly and explain any workaround instead of coining words.
- **Emotion explicitly decoded**: Emotion Sound components or Pastalie bank-slot vowels (and `x.` for non-first-person clauses) are broken down before the final rendering.
- **Consistent response structure** (adapt headings to the user's language):
  1. **Hymmnos text** (original or composed)
  2. **Emotion encoding** (Emotion Sound triad or Pastalie template + vowels)
  3. **Word-by-word gloss** (token, class/dialect, meaning, grammatical role)
  4. **Natural translation** (incorporating emotional nuance)

## Reference Map

Read only the file matching your active branch:

| File | Contents | When to use |
|------|----------|-------------|
| [scripts/lookup.py](scripts/lookup.py) | CLI search over all 1,335 lexicon entries (`meaning_en`, `meaning_cn`, `meaning_ja`, `pron`, Pastalie decoding) | Any vocabulary lookup or reverse search |
| [references/grammar-standard.md](references/grammar-standard.md) | Emotion Sounds (with pronunciation), self/non-self syntax, pronouns, passive, negation, possession, particles, persistent ES, numbers | Standard or emotionless Hymmnos |
| [references/grammar-pastalie.md](references/grammar-pastalie.md) | Emotion Verb templates, emotion vowels, `x.` subject definer, noun prefixes, `-eh`/`-aye`/`-za`, functions, hypotheticals, back-reference | Neopact Pastalie (`METHOD_`) |
| [references/grammar-advanced.md](references/grammar-advanced.md) | Binasphere Chorus encoding/decoding, pact spell lines, special characters, Hymmnos Binary, Carmena Foreluna, Ar Ciela | Binasphere, pact lines, or ancient forms |
| [references/lexicon.md](references/lexicon.md) | Categorized core vocabulary (Pastalie templates, verbs, nouns, particles, adjectives, song title elements; EN glosses) | Browsing core words by category |
| [references/examples.md](references/examples.md) | 70+ annotated real-song sentences with word-by-word glosses | Checking real lyric patterns |
| [references/culture.md](references/culture.md) | Dialects, history timeline, song types, servers, writing system, wave science, lore | Background and worldbuilding questions |
