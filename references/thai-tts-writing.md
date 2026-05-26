# Thai TTS Script Writing Conventions

## Purpose

Column M (TTS_Script_TH) contains a Thai-language version of the English script (col J), written for natural-sounding TTS playback. These are NOT direct translations — they are adapted for Thai rhythm, idiom, and spoken cadence.

## Length

- **Target:** 500-600 Thai characters
- **Range:** 400-650 chars
- **Rationale:** Thai requires fewer characters than English to say the same thing (syllabic vs alphabetic). A 500-char English script → ~400-450 Thai chars at minimum. Adding natural Thai connectors and flavor brings it to 500-600.

## Style Conventions

### Natural conversation, not literal translation
- Thai should read like someone telling a story, not reading a textbook
- Use Thai sentence connectors: `ที่`, `ซึ่ง`, `ที่ว่า`, `ดังนั้น`, `แล้ว`
- Use colloquial particles: `นะ`, `เลย`, `จริงๆ`, `ก็`
- Avoid literal English-to-Thai translation of complex constructions

### Emotional tone matches genre
- **Epic:** Dramatic openings (`ลองนึกภาพ...`, `นี่คือ...`), emphatic endings
- **Peaceful:** Soft connectors, flowy sentences, gentle vocabulary (`เงียบสงบ`, `ธรรมชาติ`)
- **Mystery:** Questioning tone, eerie vocabulary (`ลึกลับ`, `เหนือจริง`, `น่าขนลุก`)
- **Upbeat:** Energetic, short burst sentences, exclamation feel
- **Sorrow:** Somber vocabulary (`ทุกข์ทรมาน`, `เสียชีวิต`, `ราคาของสงคราม`)

### Structure
1. **Hook** — opening sentence that grabs attention in Thai
2. **Body** — 3-5 sentences of narrative, each ending naturally
3. **Closure** — concluding sentence with emotional punch or reflective note

### Vocabulary choices
- Use established Thai names for landmarks: วัดพระแก้ว not "Grand Palace"
- Keep foreign names in English script: Leonardo DiCaprio, not Thai transliteration
- Use Thai idioms where natural: `คุ้มค่าทุกย่างก้าว` (worth every step), `ไม่ใช่เรื่องเล่นๆ` (not a joke)
- Avoid overly formal/royal vocabulary unless the subject demands it

### Pacing markers
- Em-dashes (—) in the English script become natural pauses in Thai
- Rhetorical questions work well in Thai: `คุณรู้หรือไม่ว่า...?` (Did you know...?)
- Numbers written as digits: 1,237 not พันสองร้อยสามสิบเจ็ด

## Examples

**English:** "Khao San Road started life as a quiet rice market. Then the backpackers discovered it."

**Thai:** "ถนนข้าวสารเริ่มต้นจากตลาดข้าวเงียบสงบ จากนั้นแบ็กแพ็กเกอร์ค้นพบ..."

**English:** "The climb takes about an hour, and there are monkeys watching your every step."

**Thai:** "การปีนใช้เวลาประมาณหนึ่งชั่วโมง และมีลิงคอยมองทุกย่างก้าว"

## Verification

After writing, verify:
- [ ] Length 400-650 Thai chars
- [ ] Uses natural Thai connectors, not literal translation
- [ ] Emotional tone matches genre
- [ ] Opens with hook, closes with punch
- [ ] Proper nouns retained in original form
