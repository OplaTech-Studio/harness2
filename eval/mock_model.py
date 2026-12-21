#!/usr/bin/env python3
"""Scripted mock OpenAI-compatible model server for dry tests.

Replies with one harmless read tool call, then a final text message, and
reports token usage. Tasks graded against it will fail; the point is proving
the adapter/loop pipeline, not solving tasks. Port via MOCK_PORT (8792).

MOCK_MODE=loop always answers with a read tool call, so kode runs into its
step cap; it decides from the request alone, so parallel runs do not share
state. It exercises step caps and the budget notes in paired A/B dry runs.
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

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
        req = json.loads(self.rfile.read(n) or b"{}")
        step += 1
        loop_mode = os.environ.get("MOCK_MODE") == "loop"
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()

        def send(obj):
            self.wfile.write(("data: " + json.dumps(obj) + "\n\n").encode())

        if loop_mode or step % 2 == 1:
            call_id = f"call_{len(req.get('messages', []))}"
            send(chunk({"role": "assistant", "tool_calls": [
                {"index": 0, "id": call_id, "type": "function",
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
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
