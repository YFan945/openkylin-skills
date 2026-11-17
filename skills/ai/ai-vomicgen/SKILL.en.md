# VomicGen — Motion Comic Storyboard Script

## Skill Description

Converts a novel excerpt or plot segment into a 15-second motion comic storyboard script for the Seedance 2.0 platform. Includes plot capacity analysis, strict separation of narration and dialogue, character cards, 6-8 storyboard shots, micro-motion design, camera movement, and voiceover/sound effects. Optimized for AI video generation.

## Use Cases

- Want to turn a novel chapter into a motion comic video
- Need a professional storyboard script for Seedance 2.0
- Produce 15-second motion comic short videos
- Batch-generate serialized motion comic storyboards
- Convert text content into AI video

## Execution Flow

### Stage 1: User Provides the Plot

The user provides a novel chapter or plot segment.

### Stage 2: Plot Capacity Analysis

Analyze plot complexity, calculate the narration word count, and recommend an episode plan.

| Metric | Value |
|------|-----|
| Episode duration | 15 seconds |
| Narration capacity | 30-40 characters per episode |
| Episode plan | Recommended based on plot complexity |

### Stage 3: User Confirms the Plan

Choose the number of episodes and the starting plot point.

### Stage 4: Confirm the Art Style

Recommend 2-3 art styles to choose from:

| Style | Suitable for |
|------|------|
| Chinese animation style | Fantasy, wuxia |
| Japanese manga | Campus, urban |
| Ink wash style | Ancient China, historical |

### Stage 5: Confirm the Aspect Ratio

| Ratio | Suitable platforms |
|------|---------|
| 16:9 landscape | YouTube, Bilibili |
| 9:16 portrait | Douyin, Kuaishou |
| 2.35:1 widescreen | Cinematic epic feel |

### Stage 5.5: Confirm the Narration Voice

Recommend a voice based on the plot.

### Stage 6: Generate the Storyboard Script

Design 6-8 shots, 2-3 seconds each.

**15-second golden formula**:
| Element | Share |
|------|------|
| Narration | 40-60% (6-9 seconds) |
| Dialogue | 20-33% (3-5 seconds) |
| Inner monologue | 5-15% (1-2.5 seconds) |
| Pure sound effects/silence | 3-7% (0.5-1 seconds) |

Each shot contains: [Scene] static description (within 30 characters) → [Micro-motion] → [Camera] camera movement → [Audio] narration/dialogue/inner monologue (annotate volume and effects)

**Core principle**: the picture stays still while the camera moves; the person stays still while the heart moves; the body stays still while the sound moves.

### Stage 7: Mandatory Pre-Output Check

- [ ] Script wrapped in ```plaintext
- [ ] Opening includes the art style/aspect ratio/narration voice declaration
- [ ] Every shot contains [Scene] [Micro-motion] [Camera] [Audio]
- [ ] Audio annotated with [Volume:XX%]
- [ ] Scene descriptions are concrete enough for an illustrator to draw a static image
- [ ] Inner monologue volume is 20-30% lower than dialogue

### Stage 8: Post-Processing Suggestions

Copy the script to the Seedance platform, generate character reference sheets, and keep consistency across serialized episodes.

## Dependent Skills

- No special dependencies

## Outputs

1. **Motion comic storyboard script**: 15 seconds, plaintext format
2. **Character cards**: plain-text character descriptions
3. **Art style/aspect ratio/voice parameters**: for use with the Seedance platform

## Notes

1. A motion comic must be static frames + micro-motions (hair fluttering, clothing edges trembling); limb movement is forbidden
2. Narration must not exceed 40 characters per episode
3. Inner monologue must be annotated with [Volume:70-80%] and have reverb added
4. Inner monologue differs in tone from dialogue — inner monologue is slower with reverb
5. Scene descriptions must be specific enough for an illustrator to draw
6. Wrap the output in plaintext; do not use Markdown formatting symbols
