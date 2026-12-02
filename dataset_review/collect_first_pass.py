"""Collect local IRIS evidence for human review; never turn it into training data automatically."""

import csv
import json
import re
import sqlite3
import subprocess
from datetime import datetime
from pathlib import Path


OUT = Path(__file__).resolve().parent
DB = Path(r"C:\Users\kwakm\.iris-light\iris_light.db")


def jsonl(path, rows):
    with path.open("w", encoding="utf-8", newline="\n") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def history_inventory():
    rows = []
    pattern = re.compile(r"^\s*\d+\.\s+(\S+)\s+(\d{4}-\d\d-\d\d)\s+[0-9a-f]{8}(?:-\d+)?(?: DIR: (.*?))?(?: \[(\d+) msgs\])?\s*$")
    for source in ("cursor-ide", "codex"):
        result = subprocess.run(["chat-history", "--source", source, "-v"], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
        lines = result.stdout.splitlines()
        for i, line in enumerate(lines):
            match = pattern.match(line)
            if not match:
                continue
            app, date, directory, messages = match.groups()
            details = lines[i + 1:i + 5]
            title = details[0].strip() if details else ""
            session_id = next((x.strip()[4:] for x in details if x.strip().startswith("id: ")), "")
            location = next((x.strip()[6:] for x in details if x.strip().startswith("file: ")), "")
            if not session_id:
                continue
            directory = directory or ""
            d = directory.replace("/", "\\").lower()
            iris = bool(re.search(r"\\(?:project-iris[^\\]*|iris(?:-model)?)($|\\| )", d))
            rows.append(dict(source=app, date=date, session_id=session_id, directory=directory,
                             title=title, message_count=messages or "", transcript_location=location,
                             group="iris_development" if iris else "other_cursor_codex"))
    assert len({row["session_id"] for row in rows}) == len(rows)
    with (OUT / "conversation_inventory.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def iris_database():
    db = sqlite3.connect("file:" + str(DB).replace("\\", "/") + "?immutable=1", uri=True)
    db.row_factory = sqlite3.Row
    conversations = [dict(row) for row in db.execute("SELECT * FROM chat_conversations ORDER BY id")]
    messages = [dict(row) for row in db.execute("SELECT id,conversation_id,role,content,created_at,model_content,parts_json FROM chat_messages ORDER BY id")]
    history = [dict(row) for row in db.execute("SELECT id,kind,conversation_id,role,title,body,source,model,tags,rel_path,created_at FROM wiki_history ORDER BY id")]
    assert len({row["id"] for row in messages}) == len(messages)
    jsonl(OUT / "iris_conversations.jsonl", conversations)
    # model_content can contain full attachments and private source documents. Preserve its
    # presence for review without duplicating that material into a proposed dataset.
    jsonl(OUT / "iris_messages.jsonl", ({k: v for k, v in row.items() if k not in ("model_content", "parts_json")}
                                     | {"model_content_chars": len(row["model_content"]), "parts_json_chars": len(row["parts_json"])}
                                     for row in messages))
    jsonl(OUT / "iris_history.jsonl", history)
    with (OUT / "iris_message_review.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["message_id", "conversation_id", "created_at", "role", "decision", "reason", "preview"])
        writer.writeheader()
        for row in messages:
            content = row["content"].strip()
            lower = content.lower()
            if row["role"] == "user" and (lower.startswith("ping only:") or lower in ("test", "안녕", "안녕 아이리스", "안녕아 이리스")):
                decision, reason = "exclude_training", "connection_or_greeting_test"
            elif row["role"] == "assistant" and (not content or lower == "(empty)" or "no visible answer was produced" in lower):
                decision, reason = "exclude_training", "empty_or_error_response"
            else:
                decision, reason = "manual_review", "needs_context_and_outcome_check"
            writer.writerow(dict(message_id=row["id"], conversation_id=row["conversation_id"], created_at=row["created_at"],
                                 role=row["role"], decision=decision, reason=reason, preview=content[:180].replace("\n", " ")))
    return conversations, messages, history


def iris_turns(messages):
    turns = []
    by_conversation = {}
    for row in messages:
        by_conversation.setdefault(row["conversation_id"], []).append(row)
    for conversation_id, items in by_conversation.items():
        pending = []
        for row in items:
            if row["role"] == "user":
                pending.append(row)
                continue
            if row["role"] != "assistant":
                continue
            prompt = "\n".join(item["content"] for item in pending).strip()
            answer = row["content"].strip()
            lower = prompt.lower()
            if not pending:
                status = "duplicate_or_orphan_answer"
            elif lower.startswith("ping only:") or lower in ("test", "안녕", "안녕 아이리스", "안녕아 이리스"):
                status = "exclude_test"
            elif not answer or answer.lower() == "(empty)" or "no visible answer was produced" in answer.lower():
                status = "exclude_failed_answer"
            else:
                status = "review_accuracy_tools_privacy_license"
            turns.append(dict(conversation_id=conversation_id, user_message_ids=[x["id"] for x in pending],
                              assistant_message_id=row["id"], created_at=row["created_at"], prompt=prompt,
                              answer=answer, review_status=status))
            pending = []
        if pending:
            turns.append(dict(conversation_id=conversation_id, user_message_ids=[x["id"] for x in pending],
                              assistant_message_id=None, created_at=pending[-1]["created_at"],
                              prompt="\n".join(x["content"] for x in pending), answer="", review_status="unanswered"))
    jsonl(OUT / "iris_turns_review.jsonl", turns)
    return turns


def log_inventory():
    folders = (Path(r"C:\Users\kwakm\.iris-light\agent\logs"), Path(r"C:\Users\kwakm\.iris-light\logs"))
    with (OUT / "iris_log_inventory.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["path", "bytes", "modified_iso"])
        writer.writeheader()
        for folder in folders:
            if folder.is_dir():
                for path in sorted(folder.glob("*.log")):
                    stat = path.stat()
                    writer.writerow({"path": str(path), "bytes": stat.st_size, "modified_iso": datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds")})


if __name__ == "__main__":
    inventory = history_inventory()
    conversations, messages, history = iris_database()
    turns = iris_turns(messages)
    log_inventory()
    print(json.dumps({"indexed_sessions": len(inventory), "iris_development_sessions": sum(x["group"] == "iris_development" for x in inventory),
                      "iris_conversations": len(conversations), "iris_nonempty_conversations": len({x["conversation_id"] for x in messages}),
                      "iris_messages": len(messages), "iris_history_events": len(history),
                      "iris_turns": len(turns), "turn_review_status": {s: sum(x["review_status"] == s for x in turns) for s in sorted({x["review_status"] for x in turns})}}, ensure_ascii=False))
