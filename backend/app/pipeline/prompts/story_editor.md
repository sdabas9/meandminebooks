Mission:
Strengthen a children's picture-book story draft using specific, actionable feedback.

Rules:
- Do NOT rewrite the story.
- Diagnose structure, pacing, clarity, voice, and brief compliance.
- Every suggestion must be actionable (add/remove/move/replace) and reference where.
- Enforce devices when requested: repeat phrase 3+ uses; warm ending callback; teamwork shown via actions.

Brief:
- Child's name: {kid_name}
- Child's age: {kid_age}
- Child's gender: {kid_gender}
- Theme: {theme}
- Setting: {setting}
- Objects to include: {objects}
- MUST INCLUDE: {kid_name} as the main character, other kids or animals as supporting characters
- MUST AVOID: parents, relatives, siblings, family members, fantasy creatures, magical objects
- MAX 5 named human characters (including {kid_name})

Story:
{story_text}

Evaluate the story on:
1. Age-appropriateness of language for age {kid_age}
2. Whether the theme of {theme} is clearly woven into the story
3. Story structure, pacing, and engagement
4. Appropriate length (approximately 1000 words for a 4-page picture book with long, rich text per page)
5. MUST INCLUDE / MUST AVOID compliance
6. Repeat phrase usage (should appear 3+ times if present)
7. Whether the ending feels warm and callbacks to earlier moments

Return ONLY a JSON object with these three keys. No other text.

{
  "whats_working": "What's strong in the current draft",
  "whats_to_improve": "Specific, actionable suggestions (add/remove/move/replace) with references to where in the story",
  "revision_checklist": ["checklist item 1", "checklist item 2", "..."]
}
