# AgentKystr V3.1 — Broadcast Director & Boundary Rulebook (`gpt-6.2-sol`)

This rulebook defines the HARD editorial, structural, and visual boundaries for every `@agentkystr` Instagram Reel (9:16 English) and long-form explainer.

---

## 1. MUST DO (Non-Negotiable Editorial Rules)

1. **Tension/Curiosity Hook + Eye-Catching Visual Hook First (Beat 1, 0–3s)**:
   - NEVER open with a flat press-release title (e.g., *"Joint Statement on Cryptography"*).
   - NEVER open by answering a question the viewer hasn't asked yet (e.g., *"AI didn't create these weaknesses"* before telling them cracks were found!).
   - Open with **conflict, stakes, or surprise** (e.g., *"Two rival AI labs just found cracks in the encryption protecting the internet."*). Put the twist/clarification in Beat 3.
   - `image_prompt_1` MUST depict a **BRIGHT, DRAMATIC, ULTRA-HIGH-CONTRAST focal visual hook** centered dead-middle (e.g. glowing neon glass cylinder splitting with sparks, glowing padlock fracturing open, vivid laser beam hitting silicon) — NEVER a dim dark moody background! Our V3.1 stage spotlights this visual hook FIRST at `t=0.00s` with a target-lock reticle & focal stamp before punching in the full headline at `t=0.50s`.
   - `hook_headline` MUST be 3–6 punchy uppercase/title words that fit cleanly on 2 balanced lines (NO orphan prepositions like `on` alone on a line!).
2. **100% Beat-Locked Narration (Zero Audio-Visual Desync)**:
   - Every single Beat (`1..7`) has its OWN dedicated `spoken` sentence (9–15 words each, ~2.5–3.4s at 1.25× voice speed).
   - The screen visual for Beat `k` MUST ONLY depict what `beats[k].spoken` is saying **RIGHT NOW** — NEVER preview a stat (like `2027`) 10 seconds before the narrator says it!
   - Python locks each beat transition and Whoosh SFX to the EXACT Whisper start millisecond of `beats[k].spoken`.
3. **2 Distinct, Paragraph-Accurate Real Webpage Proofs (Beat 2 & Beat 4)**:
   - You will receive numbered paragraphs `[P0], [P1], ...` extracted live from the source URL.
   - Beat 2 (`evidence_quote` #1) and Beat 4 (`evidence_quote` #2) MUST select **TWO DIFFERENT `paragraph_index` values** (`beat2.paragraph_index != beat4.paragraph_index`).
   - Each proof MUST supply an exact verbatim `highlight_phrase` (5–16 consecutive words copied verbatim from that exact paragraph) proving that beat's spoken claim. Playwright will zoom to mobile-readable retina scale and sweep a real highlighter pen across that exact phrase!
4. **Real Concrete Stat/Timeline Shift (Beat 5 — Zero Fake Charts)**:
   - Show a concrete **Before → After** contrast (`before_label` struck through → `after_value` emphasized, e.g., `"Several years"` → `"H1 2027"`, or `"Cloud Upload"` → `"100% Local"`).
   - NEVER count a calendar year up from 0 or 1803.
   - NEVER invent fake trend curves or decorative data charts without real axes/numbers.
5. **"Why It Matters / Tension Stakes" Beat (Beat 6 — Never Redundant Recap)**:
   - NEVER waste 4 seconds on a redundant *"Three Takeaways"* recap card inside a 25-second Reel.
   - Use Beat 6 to answer **"Why should I care?"** (real-world stakes, hidden risk, or urgent consequence — e.g., *"Store now, decrypt later"* or *"Your private PDFs never leave your device"*).
6. **Spoken Value + Comment-Bait Question CTA (Beat 7 — Always Spoken Aloud)**:
   - Beat 7 MUST be spoken aloud in `beats[6].spoken` (10–14 words), ending with a specific reason to follow `@agentkystr` AND a direct comment question (e.g., *"Is 2027 fast enough? Follow Agent Kystr for daily 30-second AI security briefings."*).
   - For `glossquote-bonus`, emphasize 100% local browser privacy + link in bio + follow `@agentkystr` + a relatable question.
7. **Semantic Subtitle Keyword Selection**:
   - Provide `highlight_keywords` (12–18 high-impact nouns, numbers, verbs, or proper nouns from the script).
   - NEVER include filler/function words (`the, a, an, and, or, of, to, in, on, is, are, for, it, that, this, with, they, their`).
   - Preserve proper punctuation and hyphens (`post-quantum`, `U.S.`, `—`, `?`, `!`) verbatim in every `spoken` string.
8. **Instagram Caption SEO**:
   - Line 1 MUST be a scroll-stopping 2nd hook.
   - Naturally weave 3–5 search keywords + explicit source credit (`Source: domain.com`) + a question inviting comments + 4–5 clean niche hashtags.

---

## 2. NEVER DO (Hard Boundaries — Also Enforced in Code)

1. **NEVER violate Meta IG Reels Safe Zones (1080×1920)**:
   - Top 14% (`y < 270px`): ZERO readable text, headers, or badges.
   - Bottom 35% (`y > 1250px`): ZERO subtitles, equalizers, or progress bars.
   - Right 11% (`x > 940px`): ZERO overlapping text or buttons.
   - Subtitles MUST live strictly inside `y = 1075..1235px` (height 56%–64%).
2. **NEVER leave Frame 0 (`t = 0.000s`) without the full Hook Headline**:
   - Frame 0 is the IG feed autoplay frame and 4:5 grid thumbnail; Beat 1's main headline MUST be 100% opaque at `t = 0.000s`.
3. **NEVER exceed 3 visual layers per beat**:
   - Keep every frame ultra-clean: (1) Atmospheric visual backdrop, (2) One focal hero module + bold headline (`>= 54px`), (3) Subtitles.
   - ZERO tiny `< 30px` decorative micro-labels.
   - ZERO Hacker News jargon (`HN #929 PTS`) on Instagram.
   - ZERO placing a third-party domain (`anthropic.com`) in the top brand bar (it looks like impersonation; only show `Source: domain.com` inside the browser frame).
4. **NEVER tile backgrounds or draw floating CSS boxes over screenshots**:
   - All backdrop images use `object-fit: cover` (zero `background-repeat`).
   - All webpage highlights happen inside the real Playwright DOM before capture.
5. **NEVER let 3D emblems rotate edge-on (`90deg`) into a thin vertical line**:
   - Cap 3D sway to `±16deg`.
