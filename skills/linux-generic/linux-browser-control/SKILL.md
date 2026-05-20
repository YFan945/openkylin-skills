# 浏览器控制（Browser Control）

## 技能描述

通过 Chrome DevTools Protocol (CDP) 连接浏览器（支持奇安信浏览器/Chrome/Edge/Chromium），实现网页自动化操作：打开页面、截图、读取内容、执行 JavaScript、点击、输入等。无需浏览器扩展，纯命令行控制。

## 使用场景

- 抓取网页内容或截图（替代 curl/wget 处理 JS 渲染页面）
- 自动化网页操作（登录、填写表单、点击）
- 执行 JavaScript 注入，获取页面动态数据
- 监控网页变化，定时截图存档
- 为 AI Agent 提供网页访问能力

## 执行流程

### 1. 启动浏览器（CDP 模式）

```bash
python3 linux-browser-control start
```

按优先级自动查找浏览器：奇安信浏览器 → Chrome → Edge → Chromium。以 `--remote-debugging-port=9022` 参数启动，浏览器后台运行。

### 2. 打开页面

```bash
python3 linux-browser-control open https://example.com
```

返回页面 ID，供后续操作使用。

### 3. 读取页面内容

```bash
python3 linux-browser-control snapshot <page_id>
```

返回页面纯文本内容（`document.body.innerText`），适合 AI 提取信息。

### 4. 截图

```bash
python3 linux-browser-control screenshot <page_id> output.png
```

保存为 PNG 格式。

### 5. 执行 JavaScript

```bash
python3 linux-browser-control eval <page_id> "document.title"
```

### 6. 点击元素

```bash
python3 linux-browser-control click <page_id> "#submit-btn"
```

### 7. 输入文字

```bash
python3 linux-browser-control type <page_id> "#search-input" "关键词"
```

## 依赖技能

- `python3`、`curl`、`websockets` (Python 包)
- 已安装奇安信浏览器 / Chrome / Edge / Chromium 之一

## 命令一览

| 命令 | 说明 |
|------|------|
| `status` | 检查 CDP 是否开启 |
| `start` | 启动浏览器（CDP 模式） |
| `list` | 列出所有页面 |
| `open <url>` | 打开新页面 |
| `activate <id>` | 激活页面 |
| `close <id>` | 关闭页面 |
| `screenshot <id> <file>` | 截图保存 |
| `snapshot <id>` | 读取页面纯文本 |
| `eval <id> "<js>"` | 执行 JavaScript |
| `click <id> "<selector>"` | 点击元素 |
| `type <id> "<selector>" "<text>"` | 输入文字 |

## 输出产物

1. **网页截图**：PNG 格式
2. **网页纯文本内容**：页面 innerText
3. **JavaScript 执行结果**

## 注意事项

1. 必须先执行 `status` 或 `start`，确保 CDP 已开启
2. 浏览器以 `--remote-debugging-port=9022` 参数启动，需关闭已有浏览器进程
3. 浏览器进程脱离父进程，脚本退出后浏览器不关闭
4. 脚本位于技能目录下，使用完整 Python 路径调用
