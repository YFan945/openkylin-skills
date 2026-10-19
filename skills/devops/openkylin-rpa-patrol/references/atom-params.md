# Astron RPA 原子能力参数规则（踩坑总结）

改动 `scripts/patrol_flow.json` 前**必读**。以下规则来自在 openKylin 上实测
`astronverse-executor` 报错后的定位，不是文档抄录。

## 一、ParamType 只有七种

执行器 `astronverse/executor/params.py` 的 `ParamType` 枚举：

```
python / var / p_var / g_var / str / other / element
```

**没有 `int`、没有 `bool`、没有 `float`。**

| type | 执行器行为 | 适用 |
|---|---|---|
| `str` | 值两端加引号，当字符串字面量 | 普通文本参数，如 `url` |
| `python` | **原样当 Python 代码插入** | 整数、枚举、表达式 |
| `var` / `p_var` / `g_var` | 读流程/全局变量 | 步骤间传值 |
| `element` | UI 元素对象 | GUI 自动化 |

## 二、三个必踩的坑

### 坑 1：枚举不能传字符串

`Network.http_request` 的 `request_type` 是**普通 Enum 类**（不是 `str` 子类）。
`RequestType.GET == "get"` 的结果是 **False**，传字符串会让所有分支落空、行为异常。

而执行器在加载流程时**只 import 原子类本身**（`Network`），
**不会 import 该模块里的枚举**，所以直接写 `RequestType.GET` 会报：

```
NameError: name 'RequestType' is not defined
```

**正确写法** —— 用 `python` 类型 + 完整限定表达式，让它在运行时自取：

```json
{"key": "request_type", "value": [{"type": "python",
  "value": "__import__('astronverse.network.network', fromlist=['RequestType']).RequestType.GET"}]}
```

### 坑 2：整数参数必须用 `python` 类型

写 `{"type": "int", "value": 10}` 会报：

```
sequence item 0: expected str instance, list found
```

原因：`int` 不是合法 `ParamType`，执行器把它当成"未知类型"，
于是整个 `value` 列表被当作待拼接的值传下去，触发类型错误。

**正确写法**：

```json
{"key": "time_out", "value": [{"type": "python", "value": "10"}]}
```

### 坑 3：原子定义 ≠ 流程实例

这是最容易混淆的一点。

- **原子定义**（`c_atom_meta_new` 表 / `atoms.json`，共 344 个）里，
  `outputList` 的每一项**只有 `key`**，形如 `[{"key": "response"}]`。
- **流程实例**里，`parse_output()` 会读取每一项的 **`value`** 字段。

所以**照抄原子定义填进流程**，会报和坑 2 同样的
`sequence item 0: expected str instance, list found`。

**规则**：

| 场景 | `outputList` 写法 |
|---|---|
| 不保存返回结果 | `[]` （空数组） |
| 需要存到流程变量 | `[{"key": "response", "value": [{"type": "var", "value": "resp"}]}]` |

本技能的 `patrol_flow.json` 三步全部不保存结果，所以都写 `[]`。

## 三、执行器不打印 stdout —— 排查要看日志

`astronverse-executor` 执行时**不把执行细节打到标准输出**，
直接跑可能只看到一行启动信息，容易误判为"没跑"。

日志位置（本技能运行器约定）：

```
.run/logs/executor-<日期>.log
```

判定成功的权威标志是日志里出现：

```
End: ExecuteStatus.SUCCESS.{}
```

`run_patrol.sh` 就是靠比对执行前后日志的**增量行**来取本次运行结果的。

## 四、起网关与跑执行器必须同一条命令

执行器通过 `HttpStorage` 向本地网关（默认 `127.0.0.1:13159`）拉流程数据。
若分开两条命令执行，网关进程可能在 shell 退出时被回收，
执行器随即报：

```
Connection refused
```

`run_patrol.sh` 已把「起网关 → 跑执行器 → 收尾」串在同一条脚本里，直接调用即可。

## 五、atoms.json 是 dict 不是 list

从容器导出官方原子定义后，`atoms.json` 的**顶层是对象**（`{原子key: 定义}`），
不是数组。用 `d[:8]` 切片会报：

```
KeyError: slice(None, 8, None)
```

要取前几项请用 `list(d.items())[:8]`。

---

以上规则均在 openKylin 3.0 x86_64 + Python 3.13 + `astronverse-executor` 上实测。
