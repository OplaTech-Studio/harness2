#!/usr/bin/env python3
"""Scripted mock OpenAI-compatible model server for dry tests.

Replies with one harmless read tool call, then a final text message, and
reports token usage. Tasks graded against it will fail; the point is proving
the adapter/loop pipeline, not solving tasks. Port via MOCK_PORT (8792).
"""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

step = 0


def chunk(delta, finish=None):
    return {
        "id": "chatcmpl-mock",
        "object": "chat.completion.chunk",
        "created": 0,
        "model": "mock-1",
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
    }


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        body = json.dumps({"data": [{"id": "mock-1"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        global step
        n = int(self.headers.get("Content-Length", 0))
        self.rfile.read(n)
        step += 1
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()

        def send(obj):
            self.wfile.write(("data: " + json.dumps(obj) + "\n\n").encode())

        if step % 2 == 1:
            send(chunk({"role": "assistant", "tool_calls": [
                {"index": 0, "id": f"call_{step}", "type": "function",
                 "function": {"name": "read_outline",
                              "arguments": json.dumps({"path": "go.mod"})}}]}))
            send(chunk({}, "tool_calls"))
        else:
            send(chunk({"role": "assistant",
                        "content": "Mock model: no fix attempted (dry test)."}))
            send(chunk({}, "stop"))
        send({"id": "chatcmpl-mock", "object": "chat.completion.chunk", "created": 0,
              "model": "mock-1", "choices": [],
              "usage": {"prompt_tokens": 1000, "completion_tokens": 50,
                        "total_tokens": 1050}})
        self.wfile.write(b"data: [DONE]\n\n")


if __name__ == "__main__":
    port = int(os.environ.get("MOCK_PORT", "8792"))
    print(f"mock model on 127.0.0.1:{port}", flush=True)
    HTTPServer(("127.0.0.1", port), H).serve_forever()
