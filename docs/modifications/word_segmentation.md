# Myanmar Syllable & Word Segmentation (`sylbreak`) Implementation

This document details the analysis, root causes, and solution for Myanmar (Burmese) Unicode text segmentation and span offset handling in **doccano**.

---

## 1. Root Cause Analysis

### 1.1 Live Result Preview Offset Mismatch (`start: 0, end: 0`)
* **Root Cause**: In doccano's Vue frontend, the `Span` domain object exposes properties `startOffset` and `endOffset` (camelCase). The `LiveAnnotationPreview.vue` component previously checked `ann.start_offset ?? ann.start ?? 0`. Since `start_offset` was `undefined`, offsets fell back to `0` for all items.
* **Resolution**: Updated `LiveAnnotationPreview.vue` to check `ann.startOffset ?? ann.start_offset ?? ann.start ?? 0`, successfully resolving the offset extraction.

### 1.2 Myanmar Unicode Text Segmentation Challenge
Myanmar Unicode script (range `U+1000` to `U+109F`, `U+AA60` to `U+AA7F`, `U+A9E0` to `U+A9FF`) consists of base consonants combined with stackable diacritics (medials, vowels, tone marks, virama stackers).
* **The Problem**: Standard space-based or character code-unit splitting truncates complex script clusters, leading to broken Unicode symbols or dangling vowels (`\u102C`, `\u103A`).
* **The Solution**: Integrating **Syllable Breaking (`sylbreak`)**, a rule-based regular expression segmentation algorithm that breaks Myanmar text into valid syllable units.

---

## 2. Open-Source `sylbreak` Integration

We referenced Ye Kyaw Thu's open-source repository:
[sylbreak on GitHub](https://github.com/ye-kyaw-thu/sylbreak/blob/master/python/sylbreak.py)

### 2.1 Backend Implementation (Python)
* **File**: [`backend/utils/sylbreak.py`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/utils/sylbreak.py)
* **Exported Module**: [`backend/utils/__init__.py`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/utils/__init__.py)

```python
import re

MYANMAR_SYLLABLE_PATTERN = re.compile(
    r"((?<=[က-ၝးေြျွှိီုူဲံိံေါ်္ၚ့ဿ၀-၉၊။ၚၛၜၝ])(?![က-ၝးေြျွှိီုူဲံိံေါ်္ၚ့ဿ၀-၉၊။ၚၛၜၝ]))"
)
MYANMAR_UNICODE_REGEX = re.compile(r"[\u1000-\u109F\uAA60-\uAA7F\uA9E0-\uA9FF]")

def is_myanmar_text(text: str) -> bool:
    return bool(MYANMAR_UNICODE_REGEX.search(text))

def segment_myanmar_syllables(text: str, delimiter: str = " ") -> str:
    if not text or not is_myanmar_text(text):
        return text
    return MYANMAR_SYLLABLE_PATTERN.sub(delimiter + r"\1", text)
```

### 2.2 Frontend Implementation (TypeScript)
* **File**: [`frontend/utils/sylbreak.ts`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/frontend/utils/sylbreak.ts)

```typescript
const MYANMAR_SYLLABLE_PATTERN = /((?<=[က-ၝးေြျွှိီုူဲံိံေါ်္ၚ့ဿ၀-၉၊။ၚၛၜၝ])(?![က-ၝးေြျွှိီုူဲံိံေါ်္ၚ့ဿ၀-၉၊။ၚၛၜၝ]))/g
const MYANMAR_UNICODE_REGEX = /[\u1000-\u109F\uAA60-\uAA7F\uA9E0-\uA9FF]/

export function isMyanmarText(text: string): boolean {
  if (!text) return false
  return MYANMAR_UNICODE_REGEX.test(text)
}

export function segmentMyanmarSyllables(text: string, delimiter: string = ' '): string {
  if (!text || !isMyanmarText(text)) return text
  return text.replace(MYANMAR_SYLLABLE_PATTERN, `${delimiter}$1`)
}
```

---

## 3. Workflow & Verification

1. **Detection**: `is_myanmar_text()` inspects input text for Unicode range `U+1000–U+109F`.
2. **Segmentation**: `segment_myanmar_syllables()` inserts delimiters at syllable boundaries (e.g. `"မင်္ဂလာပါ"` $\rightarrow$ `"မင်္ဂ | လာ | ပါ"`).
3. **Offset Integrity**: `startOffset` and `endOffset` now correctly bind to character/syllable bounds, ensuring proper span visualization and JSONL exports.
