# Agnes画影（Agnespaint）— AI 图片/视频生成

## 技能描述

用户说"生成图片"、"生成视频"、"画图"时触发。调用 Agnes AI 免费全模态 API，据用户描述生成图片或视频，返回结果 URL。需先配置 `AGNES_API_KEY` 环境变量。

## 使用场景

- 快速生成 AI 图片配图，无需本地 GPU
- 制作短视频素材，5~30 秒短视频生成
- 内容创作、社交媒体配图生成
- 原型设计阶段的视觉素材快速产出
- 批量生成多张图片供挑选

## 执行流程

### 1. 识别意图

| 用户说 | 操作 |
|--------|------|
| "画图/生成图片/做张图……" | 图片 |
| "生成视频/短片/短视频……" | 视频 |
| 未明确 | 默认图片，可反问确认 |

### 2. 确认 Prompt

向用户展示将要发送的描述文字，经确认后再调 API。勿擅自修改或缩写用户描述。

### 3. 调用 API

通用 curl 骨架：

```bash
curl -s https://apihub.agnes-ai.com/v1/{ENDPOINT} \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $AGNES_API_KEY" \
  -d '{...}'
```

端点与模型：

| 能力 | 端点 | 模型名 |
|------|------|--------|
| 图片 | `images/generations` | `agnes-image-2.0-flash` |
| 视频 | `video/generations` | `agnes-video-v2.0` |

图片参数：

| 参数 | 说明 | 默认 |
|------|------|------|
| `prompt` | 图片描述（中/英） | 必填 |
| `n` | 生成张数 | 1 |
| `size` | 尺寸 | `1024x1024` |
| `model` | 模型名 | `agnes-image-2.0-flash` |

视频参数：

| 参数 | 说明 | 默认 |
|------|------|------|
| `prompt` | 视频描述 | 必填 |
| `duration` | 时长（秒），支持 5~30 | 5 |
| `size` | 尺寸 | `1280x768` |
| `model` | 模型名 | `agnes-video-v2.0` |

### 4. 视频轮询

视频为异步任务。提交后得到 `task_id`，每 10~15 秒轮询进度（超时建议 120 秒）：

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

### 5. 返回结果

展示图片或视频 URL，询问用户"还要再生成吗？"。如需重试，返回步骤 2。

## 依赖技能

- 无特殊依赖

## 输出产物

1. **图片 URL**：`data[0].url`，可直接在浏览器中查看
2. **视频 URL**：`remixed_from_video_id` 或 `url`，异步生成后返回
3. **多张图片**：当 `n > 1` 时返回数组，逐一展示

## 注意事项

1. 勿将 `AGNES_API_KEY` 暴露在日志或 prompt 中
2. 勿高频轮询视频接口，间隔 ≥10 秒
3. 勿一次生成多张图/多个视频而未先问用户
4. 勿假设视频同步返回——必须轮询至 `completed`
5. 轮询设置超时机制（建议 120 秒），避免无限等待
6. API Key 获取：访问 [platform.agnes-ai.com](https://platform.agnes-ai.com/) → API Keys → Create API Key
