# ImgMuse — AI Drawing Prompt Generator

## Skill Description

Given a topic description, the AI autonomously analyzes the subject's features, decides the art style, and recommends colors and composition, outputting a structured AI drawing Prompt. Supports comprehensive analysis across 14 dimensions and four output formats — Markdown/JSON/plain text/English — suitable for mainstream drawing tools such as Midjourney, Stable Diffusion, and DALL-E.

## Use Cases

- Want to draw with AI but don't know how to write the Prompt
- Need structured, high-quality drawing prompts
- Generating illustration Prompts for characters/scenes/products
- Social media illustration creation
- Keeping a consistent style across a series of illustrations

## Execution Flow

### 1. Understand the Request

Confirm the generation topic, purpose, and special requirements (style preference, aspect ratio, whether text is needed).

### 2. Analyze the Subject

The AI autonomously: researches/analyzes the subject's background, extracts signature features, and determines the worldview tone.

### 3. Decide the Style

The AI recommends the most suitable style based on the topic's characteristics. If the user has an explicit preference, follow it first.

### 4. Fill In the 14 Dimensions

| Layer | Dimensions | Description |
|------|------|------|
| **Subject layer** | subject / age / model / face / pose / hair | What the subject is, age, body type, facial features, pose, hairstyle |
| **Costume layer** | costume | Clothing material, color, style |
| **Style layer** | style / mood | Art style, emotional atmosphere |
| **Environment layer** | environment / lighting / composition | Scene, lighting, composition |
| **Control layer** | negative / aspect_ratio | Elements to avoid, aspect ratio |

For each dimension, write a basic description first, then list features (3-5 keywords) and add details.

### 5. Output

Output four formats:

| Format | Purpose |
|------|------|
| Structured Markdown version | Full dimension descriptions, easy to understand |
| JSON version | Easy to call programmatically / edit further |
| Plain-text version | Copy directly into a drawing tool |
| English version | For Midjourney/Stable Diffusion |

## Style Reference Table

| Style | Keywords | Best for |
|------|--------|------|
| Makoto Shinkai anime style | Makoto Shinkai anime, detailed background | Emotional storytelling |
| Cyberpunk | cyberpunk, neon lights, rain | Sci-fi, urban dark side |
| Ink wash | ink wash painting, brush stroke | Ancient China, wuxia |
| Ukiyo-e | ukiyo-e, woodblock print | Japanese style, traditional |
| Impasto | impasto, oil painting texture | Epic, fantasy |
| Minimalist | minimalist, clean lines | Modern, conceptual |
| 3D render | 3D render, Octane render | Product showcase, photorealism |

## Aspect Ratio Guide

| Ratio | Purpose |
|------|------|
| 2:3 | Vertical posters, character portraits |
| 16:9 | Wide scenes, desktop wallpapers |
| 9:16 | Phone wallpapers, short-video covers |
| 1:1 | Social media avatars |
| 4:3 | Narrative illustrations |
| 21:9 | Cinematic widescreen |

## Dependent Skills

- No special dependencies

## Outputs

1. **Structured Markdown Prompt**: with full dimension descriptions
2. **JSON-format Prompt**: easy to call programmatically
3. **Plain-text Prompt**: ready to copy and use
4. **English Prompt**: for Midjourney/Stable Diffusion

## Notes

1. Keep text content strictly separated from style parameters
2. Lock the same set of style keywords for all illustrations in a series
3. If text is needed, confirm the content with the user before generating
4. Skip the age/face/pose/hair dimensions when there is no human figure
