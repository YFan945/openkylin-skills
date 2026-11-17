# Musecard — Emotion Quote Illustration Cards

## Skill Description

Turns a sentence or an emotion into a 9:16 vertical illustration card with text. Supports 5 art styles, a moe-element library, and incremental cuteness escalation. Designed for social media content creation, suitable as illustrations for Xiaohongshu, WeChat Moments, and WeChat Official Accounts.

## Use Cases

- Turn a quote/copy line into a beautiful illustration card
- Create social media illustrations (Xiaohongshu, WeChat Moments, WeChat Official Accounts)
- "Pain literature" quote card series for OI contests
- Emotion expression illustrations (loneliness, healing, warmth, burning passion)
- Anime moe-girl style illustration creation

## Execution Flow

### 1. Intent Recognition and Style Decision

Identify the topic/emotion/subject/style preference in the user's input.

| User says | AI response |
|--------|---------|
| "Anime moe girl", "make it cuter" | Lock in the Starry Anime style + moe elements |
| "Not cute enough", "a bit more moe" | Escalate moe elements (twin tails, ahoge, teardrop mole, etc.) |
| "Healing loneliness", "moon shadow" | Lock in the Moon Shadow picture-book style |
| No style specified | The AI chooses automatically based on the emotion |

### 2. Copy Confirmation

If the user has not provided the final copy, offer 3 copy options to choose from. Enter generation only after the copy is confirmed.

### 3. Generate the Drawing Prompt

Compose the Prompt from the following dimensions:

| Dimension | Description |
|------|------|
| **Style** | Keywords of the selected style |
| **Subject** | Main character and moe elements |
| **Scene** | Scene and emotional elements |
| **Atmosphere** | Lighting and color mood |
| **Moepoints** | Moe elements (required for anime style) |
| **Text** | Final copy text |

### 4. Handling User Feedback

When the user says "not cute enough" → escalate moe elements directly on the existing Prompt; do not rerun the whole flow.

### 5. Render the Image

Generate a 9:16 vertical image with an AI drawing tool (Gemini/Midjourney/Stable Diffusion).

## Style Library

| Style | Features | Best for |
|------|------|------|
| **Floating-light sketch** | Fashion illustration, loose ink lines, soft pastels | Urban, outfits, relaxed vibe |
| **Moon Shadow picture-book** | Jimmy Liao picture-book style, watercolor texture, dreamy atmosphere | Loneliness, healing, rainy nights |
| **Botanical watercolor** | Plant watercolors, soft strokes, natural feel | Nature, spring/summer, breathing room |
| **Starry Anime** | Anime, high-quality illustration, rich colors | Moe girls, game character art, poster impact |
| **Genshin style** | Game character art, volumetric light, saturated colors | Character art, beautiful scenes |

## Dependent Skills

- AI drawing tool (Gemini 3.1 Flash / Midjourney / Stable Diffusion)
- `imageGenerate` capability (if applicable)

## Outputs

1. **Illustration card**: 9:16 vertical image file
2. **Drawing Prompt**: the complete prompt, copyable to other tools
3. **Publishing suggestions**: platform captions and tags

## Notes

1. Generate the image only after the copy is confirmed by the user
2. On "not cute enough" feedback, escalate moe elements directly instead of rerunning the full flow
3. Follow the user's specified style first; do not force the default style
4. Keep the style consistent within a series
