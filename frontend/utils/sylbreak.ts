/**
 * sylbreak.ts - Syllable segmentation for Myanmar Unicode text (Frontend TypeScript)
 * Adapted from Ye Kyaw Thu's sylbreak open-source repository:
 * https://github.com/ye-kyaw-thu/sylbreak/blob/master/python/sylbreak.py
 */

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

export function getMyanmarSyllables(text: string): string[] {
  if (!text || !isMyanmarText(text)) return text ? [text] : []
  const segmented = text.replace(MYANMAR_SYLLABLE_PATTERN, ' $1')
  return segmented.split(' ').filter((s) => s.length > 0)
}
