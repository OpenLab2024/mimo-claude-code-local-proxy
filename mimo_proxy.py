import json
import os

import httpx
import uvicorn
from fastapi import FastAPI, Request, Response


app = FastAPI()

# MiMo Anthropic-compatible upstream endpoint.
MIMO_BASE_URL = os.environ.get(
    "MIMO_BASE_URL",
    "https://token-plan-cn.xiaomimimo.com/anthropic",
)

# Store reasoning_content per Claude Code session so assistant messages can be
# replayed in the format expected by MiMo.
session_reasoning = {}


async def process_messages(session_id: str, messages: list) -> list:
    processed = []
    last_reasoning = session_reasoning.get(session_id)

    for msg in messages:
        role = msg.get("role")
        content = msg.get("content")

        # MiMo may reject image parts in coding agents. Keep text parts only.
        if isinstance(content, list):
            text_parts = []
            for part in content:
                if isinstance(part, dict) and part.get("type") == "text":
                    text_parts.append(part)
            msg = {
                **msg,
                "content": text_parts
                if text_parts
                else [{"type": "text", "text": "[Image content filtered by proxy]"}],
            }

        # Reattach reasoning_content for prior assistant messages.
        if role == "assistant" and last_reasoning:
            msg = {**msg, "reasoning_content": last_reasoning}

        processed.append(msg)

    return processed


async def save_reasoning(session_id: str, body: bytes) -> None:
    try:
        data = json.loads(body)
        choices = data.get("choices", [])
        if choices:
            msg = choices[0].get("message", {})
            if "reasoning_content" in msg:
                session_reasoning[session_id] = msg["reasoning_content"]
    except Exception:
        pass


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"])
async def proxy(request: Request, path: str):
    session_id = request.headers.get("x-session-id", "default")
    target_url = f"{MIMO_BASE_URL.rstrip('/')}/{path}"

    body = await request.body()
    headers = {
        key: value
        for key, value in request.headers.items()
        if key.lower() not in ("host",)
    }

    if body and "chat/completions" in path:
        try:
            data = json.loads(body)
            messages = data.get("messages", [])
            data["messages"] = await process_messages(session_id, messages)
            body = json.dumps(data).encode("utf-8")
        except Exception as exc:
            print(f"[MiMo Proxy] Failed to process request body: {exc}")

    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.request(
            method=request.method,
            url=target_url,
            content=body,
            headers=headers,
            params=request.query_params,
        )
        response_body = await resp.aread()

    if "chat/completions" in path:
        await save_reasoning(session_id, response_body)

    return Response(
        content=response_body,
        status_code=resp.status_code,
        headers={
            key: value
            for key, value in resp.headers.items()
            if key.lower() not in ("transfer-encoding", "content-encoding")
        },
    )


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8787)
