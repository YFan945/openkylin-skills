# GridTale — Grid-Style Hand-Drawn Story Illustration

## Skill Description

Given a story topic or synopsis, the AI recommends the number of grid panels (4/6/9) based on content complexity, and supports a reference image to keep the character's appearance consistent. Offers 6 hand-drawn styles to choose from and generates a complete grid-style hand-drawn story illustration, suitable for posting on Xiaohongshu, WeChat Official Accounts, and WeChat Moments.

## Use Cases

- Turn an everyday anecdote into a grid-panel comic story
- Add grid-style story illustrations to WeChat Official Account articles
- Turn fun moments from gatherings/trips into story illustrations
- Visual presentation of educational stories
- Comic-strip-style explanation of product usage scenarios

## Execution Flow

### 1. Confirm the Protagonist's Appearance

Ask the user to provide a protagonist image (a full-body front-facing photo works best). If a reference image is provided, record its URL and visual features; otherwise generate one with AI and record it.

### 2. Confirm the Story Topic

The user provides the topic or synopsis. If it is too vague, ask one follow-up question to focus it.

### 3. AI Analysis and Grid Recommendation

| Grid | Suitable scenarios | Typical stories |
|------|---------|---------|
| **4-panel** | Single event, quick twist | Jokes, small daily joys |
| **6-panel** | Dual-line narrative, steady progression | Emotional stories, growth moments |
| **9-panel** | Interwoven threads, complete arc | Adventure stories, emotional journeys |

The user picks one of the recommended options.

### 4. Choose a Hand-Drawn Style

| Style | Features |
|------|------|
| Minimal doodle | Black-and-white lines with 1-2 accent colors |
| Watercolor picture-book | Soft watercolor washes, warm tones |
| Pencil sketch | Fine pencil strokes, grayscale layers |
| Japanese manga | Big eyes, exaggerated expressions, screentone |
| Vintage comic strip | Fine line work, classic palette |
| Children's crayon | Bold crayon strokes, vivid colors |

### 5. Arrange the Panel Storyline

Arrange the story in a three-act structure. Each panel contains a scene description + a caption of no more than 15 characters.

**4-panel (2×2)**: Opening tone-setting → Twist trigger → Climax → Story ending
**6-panel (2×3)**: Act 1 (1-2) → Act 2 (3-4) → Act 3 (5-6)
**9-panel (3×3)**: Act 1 (1-3) → Act 2 (4-6) → Act 3 (7-9)

### 6. Generate the Grid Story Illustration

Generate with an AI drawing tool; the protagonist reference image must be passed in. Choose the aspect ratio by grid type: 4/9-panel → 1:1, 6-panel → 3:4.

### 7. Assemble the Output

Include: the protagonist image, the grid story illustration, per-panel captions, the full Prompt, and publishing suggestions.

## Dependent Skills

- AI drawing tool (with the imageGenerate capability)
- Reference image URL (provided by the user or generated)

## Outputs

1. **Grid story illustration**: image in 1:1 or 3:4 ratio
2. **Story captions**: caption for each panel
3. **Drawing Prompt**: the complete prompt
4. **Publishing suggestions**: platform, title, tags

## Notes

1. The `source_image_urls` parameter must be passed in; otherwise the character's appearance will deform
2. Each panel caption must not exceed 15 characters
3. Mark each panel with its sequence number in the top-left corner
4. Generate only after the grid plan and style are confirmed
