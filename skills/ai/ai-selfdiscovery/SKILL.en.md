# SelfDiscovery — Guided Self-Exploration

## Skill Description

Guides the user through deep self-exploration via conversational Q&A. Asks at most 8 questions in a progressive way, then generates an "AI's view of you" analysis report and a first-person narrative article. Helps the user clarify personality traits, core values, and thinking patterns.

## Use Cases

- Want to understand yourself better and organize your life experiences
- Feeling lost and wanting to sort out your thoughts
- Doing a life review and revisiting key turning points
- Curious about "what you look like through AI's eyes"
- Preparing material for a self-introduction

## Execution Flow

### Step 0: Collect Basic Information

Naturally woven into the opening of the conversation (not counted against the 8-question quota):
- Name, gender (for pronouns), age range

### Step 1: Progressive Interview

At most 8 questions, moving from easy to hard, concrete to abstract, experiences to patterns.

**Per-round output format**:
1. Restate to confirm (one sentence that receives the user's answer)
2. Instant insight (brief, to the point)
3. Follow-up question (1)

**Wrap-up conditions** (enter Step 2 when any is met):

| Condition | Handling |
|------|------|
| All 8 questions asked | Wrap up automatically |
| User says "stop / enough" | Stop immediately |
| 2 consecutive brief answers | Wrap up proactively |
| User says "I don't know" | Change topics or wrap up |

### Step 2: Generate the "AI's View of You" Analysis Report

- **Overall impression**: one vivid sentence that captures the essence
- **Personality traits**: 3-5 keywords, each explained based on the user's actual answers
- **Core values**: what matters most to the user and how it shapes their choices
- **Thinking patterns**: how the user understands problems, handles conflict, and makes decisions
- **Unique highlights**: traits the user may not have noticed
- **Further exploration**: 2-3 directions worth exploring in depth

### Step 3: Write the First-Person Article

Write a WeChat Official Account-style article in the first person ("I"), starting from concrete scenes instead of directly generalizing life lessons.

**Article structure**: Scene opening → Key turning points → Evolution of self-understanding → Open ending

### Step 4: Illustration Suggestions

Provide descriptions for the cover image and article illustrations.

## Dependent Skills

- No special dependencies

## Outputs

1. **"AI's view of you" analysis report**: analysis of personality traits, values, and thinking patterns
2. **First-person WeChat Official Account article**: a publishable narrative article
3. **Illustration suggestions**: descriptions of the cover and article illustrations

## Notes

1. Ask at most 8 questions; wrap up when the quota is reached
2. When the user says "I don't know", change topics or wrap up; do not press hard
3. When gender is unknown, use "the user" instead of arbitrarily guessing he/she
4. Every judgment must be based on the user's own words; do not fabricate experiences or emotions
5. Do not treat the user as a cold "sample to be analyzed"
