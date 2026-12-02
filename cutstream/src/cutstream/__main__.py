import argparse
import json
import sys

from . import Plan


def generate_text(event, done):
    if "response" in event:
        return event["response"]
    if done or "thinking" in event:
        return ""
    raise ValueError("expected a generate response field")


def chat_text(event, done):
    if done and "message" not in event and "response" not in event:
        return ""
    message = event.get("message")
    if not isinstance(message, dict):
        raise ValueError("expected an Ollama chat message")
    if message.get("role", "assistant") != "assistant":
        raise ValueError("expected an assistant message")
    if "content" in message:
        return message["content"]
    if done or "thinking" in message or "tool_calls" in message:
        return ""
    raise ValueError("expected chat message content")


def ollama_chunks(lines, extract_text):
    """Decode visible text from one Ollama NDJSON response."""
    for line in lines:
        if not line.strip():
            continue
        event = json.loads(line)
        if not isinstance(event, dict):
            raise ValueError("expected a JSON object")
        if "error" in event:
            raise ValueError(f"Ollama error: {event['error']}")
        done = event.get("done", False)
        if not isinstance(done, bool):
            raise ValueError("expected a boolean done field")
        text = extract_text(event, done)
        if not isinstance(text, str):
            raise ValueError("expected a string text field")
        if text:
            yield text.encode("utf-8")
        if done:
            return
    raise ValueError("stream ended before an Ollama done record")


def main():
    parser = argparse.ArgumentParser(description="Stream stdin through a set of literal UTF-8 stop strings.")
    parser.add_argument("--stop", action="append", required=True, metavar="TEXT")
    parser.add_argument("--input-format", choices=("raw", "ollama-generate", "ollama-chat"), default="raw",
                        help="stdin format (default: raw bytes)")
    args = parser.parse_args()
    if "" in args.stop:
        parser.error("stop strings must be nonempty")
    plan = Plan(stop.encode("utf-8") for stop in args.stop)
    if args.input_format == "ollama-generate":
        chunks = ollama_chunks(sys.stdin.buffer, generate_text)
    elif args.input_format == "ollama-chat":
        chunks = ollama_chunks(sys.stdin.buffer, chat_text)
    else:
        chunks = iter(lambda: sys.stdin.buffer.read1(16384), b"")
    try:
        for chunk in plan.filter(chunks):
            sys.stdout.buffer.write(chunk)
            sys.stdout.buffer.flush()
    except ValueError as exc:
        parser.exit(1, f"cutstream: {exc}\n")


if __name__ == "__main__":
    main()
