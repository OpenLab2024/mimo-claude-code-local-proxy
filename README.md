# MiMo Claude Code Local Proxy

一个本地代理服务，用于在 Claude Code、cc-switch 等编程 IDE 或智能体工具中使用 `mimo-v2.5-pro`，绕过常见的兼容性报错：

- `API Error: 400 Param Incorrect`
- `There's an issue with the selected model (mimo-V2.5-pro). It may not exist or you may not have access to it. Run --model to pick a different model.`

这个方案只需要在本地启动一个 Python 代理服务，然后在 cc-switch 中把 Claude API 地址指向 `http://127.0.0.1:8787`。它不会改动 cc-switch 本身，也不会影响 cc-switch 的正常使用方式。

## 原理

代理会把 Claude Code / cc-switch 发出的请求转发到 MiMo 的 Anthropic-compatible API：

```text
https://token-plan-cn.xiaomimimo.com/anthropic
```

同时会做两件兼容处理：

1. 过滤消息里的图片内容，只保留文本内容，减少 MiMo 返回 `400 Param Incorrect` 的概率。
2. 按会话缓存并补回 `reasoning_content`，避免部分上下文格式不兼容导致模型不可用。

## 安装

需要 Python 3.10 或更高版本。

```bash
git clone https://github.com/YOUR_NAME/mimo-claude-code-local-proxy.git
cd mimo-claude-code-local-proxy

python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

macOS / Linux 激活虚拟环境：

```bash
source .venv/bin/activate
```

## 启动代理

```bash
python mimo_proxy.py
```

启动成功后，本地代理地址是：

```text
http://127.0.0.1:8787
```

如果你习惯用 PyCharm，也可以直接打开本项目，在 PyCharm 中运行 `mimo_proxy.py`。

## cc-switch 配置

在 cc-switch 中新增一个供应商，例如：

- 供应商名称：`MiMo-LocalProxy`
- 请求地址：`http://127.0.0.1:8787`
- API Key：填写你的 MiMo token plan key

也可以使用类似下面的 JSON 配置：

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "http://127.0.0.1:8787",
    "ANTHROPIC_AUTH_TOKEN": "你的 MiMo token plan key",
    "ANTHROPIC_MODEL": "mimo-v2.5-pro",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": "mimo-v2.5-pro",
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "mimo-v2.5-pro",
    "ANTHROPIC_DEFAULT_OPUS_MODEL": "mimo-v2.5-pro"
  }
}
```

注意：`ANTHROPIC_BASE_URL` 不要以斜杠结尾。

## 自定义上游地址

默认上游地址是 MiMo token plan 的 Anthropic-compatible API。如果后续 MiMo 地址变化，可以通过环境变量覆盖：

```bash
set MIMO_BASE_URL=https://your-upstream.example.com/anthropic
python mimo_proxy.py
```

PowerShell：

```powershell
$env:MIMO_BASE_URL = "https://your-upstream.example.com/anthropic"
python mimo_proxy.py
```

## 安全提示

- 不要把 MiMo token、GitHub token 或任何 API key 提交到仓库。
- 不要把 `.env`、IDE 本地配置、日志文件提交到仓库。
- 如果 token 曾经发到聊天、截图、Issue 或公开仓库中，请立即撤销并重新生成。

## 免责声明

这是一个本地兼容代理示例，请自行确认 MiMo、Claude Code、cc-switch 的使用条款和 API 调用规则。
