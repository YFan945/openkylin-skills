# Agnespaint — AI Image/Video Generation

## Skill Description

Triggered when the user says "generate an image", "generate a video", or "draw a picture". Calls the Agnes AI free omni-modal API to generate an image or video from the user's description and returns the result URL. The `AGNES_API_KEY` environment variable must be configured first.

## Use Cases

- Quickly generate AI illustration images without a local GPU
- Produce short-video material; supports 5–30 second clips
- Content creation and social media illustration
- Rapid visual asset output during the prototyping stage
- Batch-generate multiple images to choose from

## Execution Flow

### 1. Identify Intent

| User says | Action |
|--------|------|
| "Draw / generate an image / make a picture..." | Image |
| "Generate a video / clip / short video..." | Video |
| Unclear | Default to image; may ask back to confirm |

### 2. Confirm the Prompt

Show the user the description text that will be sent, and call the API only after confirmation. Do not modify or abbreviate the user's description on your own.

### 3. Call the API

Generic curl skeleton:

```bash
curl -s https://apihub.agnes-ai.com/v1/{ENDPOINT} \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $AGNES_API_KEY" \
  -d '{...}'
```

Endpoints and models:

| Capability | Endpoint | Model name |
|------|------|--------|
| Image | `images/generations` | `agnes-image-2.0-flash` |
| Video | `video/generations` | `agnes-video-v2.0` |

Image parameters:

| Parameter | Description | Default |
|------|------|------|
| `prompt` | Image description (Chinese/English) | Required |
| `n` | Number of images to generate | 1 |
| `size` | Size | `1024x1024` |
| `model` | Model name | `agnes-image-2.0-flash` |

Video parameters:

| Parameter | Description | Default |
|------|------|------|
| `prompt` | Video description | Required |
| `duration` | Duration in seconds; supports 5–30 | 5 |
| `size` | Size | `1280x768` |
| `model` | Model name | `agnes-video-v2.0` |

### 4. Video Polling

Video generation is an asynchronous task. After submission you get a `task_id`; poll the progress every 10–15 seconds (recommended timeout: 120 seconds):

```bash
# 提交视频任务
TASK_ID=$(curl -s https://apihub.agnes-ai.com/v1/video/generations \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $AGNES_API_KEY" \
  -d '{"model":"agnes-video-v2.0","prompt":"...","duration":5}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin).get('task_id',''))")

# 轮询至 completed 或 failed（间隔 12 秒，超时 120 秒）
TIMEOUT=120; ELAPSED=0
while [ $ELAPSED -lt $TIMEOUT ]; do
  resp=$(curl -s "https://apihub.agnes-ai.com/v1/video/generations/$TASK_ID" \
    -H "Authorization: Bearer $AGNES_API_KEY")
  status=$(echo "$resp" | python3 -c "import sys,json; print(json.load(sys.stdin).get('data',{}).get('status',''))")
  progress=$(echo "$resp" | python3 -c "import sys,json; print(json.load(sys.stdin).get('data',{}).get('progress',0))")
  echo "[$progress%] $status"
  [ "$status" = "completed" ] && break
  [ "$status" = "failed" ] && echo "生成失败" && break
  sleep 12; ELAPSED=$((ELAPSED + 12))
done
[ $ELAPSED -ge $TIMEOUT ] && echo "轮询超时"

# 取结果 URL
url=$(echo "$resp" | python3 -c "import sys,json; d=json.load(sys.stdin).get('data',{}); print(d.get('remixed_from_video_id') or d.get('url') or '')")
echo "视频 URL: $url"
```

### 5. Return Results

Show the image or video URL and ask the user "Would you like to generate more?". To retry, go back to step 2.

## Dependent Skills

- No special dependencies

## Outputs

1. **Image URL**: `data[0].url`, viewable directly in a browser
2. **Video URL**: `remixed_from_video_id` or `url`, returned after asynchronous generation completes
3. **Multiple images**: when `n > 1` an array is returned; present them one by one

## Notes

1. Never expose `AGNES_API_KEY` in logs or prompts
2. Do not poll the video endpoint at high frequency; keep the interval ≥10 seconds
3. Do not generate multiple images/videos at once without asking the user first
4. Do not assume the video returns synchronously — you must poll until `completed`
5. Set a polling timeout mechanism (120 seconds recommended) to avoid waiting indefinitely
6. To get an API Key: visit [platform.agnes-ai.com](https://platform.agnes-ai.com/) → API Keys → Create API Key
