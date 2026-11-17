# Browser Control (Browser Control)

## Skill Description

Connects to browsers via the Chrome DevTools Protocol (CDP) (QiAnXin Browser/Chrome/Edge/Chromium supported) to automate web operations: opening pages, taking screenshots, reading content, executing JavaScript, clicking, typing, and more. No browser extension required — pure command-line control.

## Use Cases

- Scraping web content or taking screenshots (replacing curl/wget for JS-rendered pages)
- Automating web operations (login, form filling, clicking)
- Injecting JavaScript to fetch dynamic page data
- Monitoring page changes with scheduled screenshot archiving
- Providing web access capability for AI Agents

## Execution Flow

### 1. Start the Browser (CDP Mode)

```bash
python3 linux-browser-control start
```

Browsers are auto-detected in priority order: QiAnXin Browser → Chrome → Edge → Chromium. It starts with the `--remote-debugging-port=9022` argument, and the browser runs in the background.

### 2. Open a Page

```bash
python3 linux-browser-control open https://example.com
```

Returns a page ID for use in subsequent operations.

### 3. Read Page Content

```bash
python3 linux-browser-control snapshot <page_id>
```

Returns the page's plain-text content (`document.body.innerText`), suitable for AI information extraction.

### 4. Take a Screenshot

```bash
python3 linux-browser-control screenshot <page_id> output.png
```

Saves in PNG format.

### 5. Execute JavaScript

```bash
python3 linux-browser-control eval <page_id> "document.title"
```

### 6. Click an Element

```bash
python3 linux-browser-control click <page_id> "#submit-btn"
```

### 7. Type Text

```bash
python3 linux-browser-control type <page_id> "#search-input" "关键词"
```

## Dependencies

- `python3`, `curl`, `websockets` (Python package)
- One of QiAnXin Browser / Chrome / Edge / Chromium installed

## Command Reference

| Command | Description |
|------|------|
| `status` | Check whether CDP is enabled |
| `start` | Start the browser (CDP mode) |
| `list` | List all pages |
| `open <url>` | Open a new page |
| `activate <id>` | Activate a page |
| `close <id>` | Close a page |
| `screenshot <id> <file>` | Save a screenshot |
| `snapshot <id>` | Read the page as plain text |
| `eval <id> "<js>"` | Execute JavaScript |
| `click <id> "<selector>"` | Click an element |
| `type <id> "<selector>" "<text>"` | Type text |

## Outputs

1. **Web page screenshots**: PNG format
2. **Web page plain-text content**: the page innerText
3. **JavaScript execution results**

## Notes

1. Run `status` or `start` first to ensure CDP is enabled
2. The browser starts with the `--remote-debugging-port=9022` argument; existing browser processes must be closed first
3. The browser process is detached from its parent; the browser stays open after the script exits
4. The script resides in the skill directory; invoke it with the full Python path
