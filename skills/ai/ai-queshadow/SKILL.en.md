# QueShadow — AI Video Storyboard Script

## Skill Description

An AI video creative partner. Refines the user's video idea through interactive dialogue and generates professional storyboard scripts and Seedance prompts. Covers the full pipeline: character design, shot pacing, dialogue and sound effects, and voiceover production.

## Use Cases

- Have a video idea that needs to be expanded into a full script
- Need to prepare prompts for AI video generation platforms (Seedance/Jimeng)
- Produce 5s/10s/15s/30s short videos
- Design characters and scenes, plan camera movement
- Add dialogue, narration, inner monologue, and sound effects to a video

## Execution Flow

### 1. Confirm Requirements

Collect the user's video content description; confirm material type, target duration, and video type.

### 2. Analyze the Story and Recommend a Style

Analyze the story's core and recommend a visual style:

| Style | Suitable for |
|------|------|
| Realistic | Drama, emotion |
| Anime | Fantasy, campus |
| Ink wash | Ancient China, wuxia |
| Cyberpunk | Sci-fi, urban |

### 3. Design Character Anchors

Define each character's visual features (face, clothing, signature props) to keep their look consistent throughout the video.

### 4. Plan the Shot Count

| Duration | Shot count |
|------|--------|
| 5s | 3-4 |
| 10s | 5-7 |
| 15s | 7-10 |
| 30s | 12-18 |

### 5. Dialogue and Sound Design

| Element | Length/duration |
|------|----------|
| Dialogue | 4-12 characters per line, natural and conversational |
| Inner monologue | 6-15 characters per line, slower with breathing room |
| Narration | 8-15 characters per line, advances the plot |

**Audio layering** (near to far): inner monologue → dialogue → narration → ambient sound → music → special-effect sounds

### 6. Confirm the Aspect Ratio

Landscape 16:9 / Portrait 9:16 / Widescreen 2.35:1

### 7. Generate the Storyboard Script

Output the complete script (from first frame to last frame); annotate each shot with scene, camera movement, dialogue, sound, and duration.

**Last-frame convention**: cut to black quickly in the final 0.3 seconds.

## Dependent Skills

- No special dependencies

## Outputs

1. **Storyboard script**: plain-text format, from first frame to last frame
2. **Seedance prompt**: ready to use
3. **Character design description**: face, clothing, props
4. **Dialogue and sound annotations**: dialogue, inner monologue, sound layers

## Notes

1. Read the specification document before generating; do not write from memory
2. Match the shot count strictly to the duration; do not exceed the range
3. Mix long and short lines; build conflict escalation and subtext
4. Inner monologue is indispensable — it is the core device for advancing a short drama
5. Cut to black quickly in the last 0.3 seconds of the final frame
