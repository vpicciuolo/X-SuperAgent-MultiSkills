#!/usr/bin/env python3
"""Local mode, queue, approval, cap, dedupe, and receipt manager for OYYO X."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

VERSION = "1.0.0"
COPYRIGHT = "VINCENZO PICCIUOLO (C) 2026 HRN INNOVATION TECHNOLOGIES LTD"
PLUGIN_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = PLUGIN_ROOT / "templates"
MODES = ("manual", "browser-assisted", "official-api")
SCOPES = ("read", "publish", "manage")
READ_ACTIONS = {
    "inspect_feed",
    "inspect_profile",
    "inspect_notifications",
    "inspect_post",
    "inspect_analytics",
    "research_topic",
}
PUBLISH_ACTIONS = {"publish_post", "publish_thread", "reply", "quote_post"}
MANAGE_ACTIONS = {"edit_profile", "custom"}
ACTION_TYPES = tuple(sorted(READ_ACTIONS | PUBLISH_ACTIONS | MANAGE_ACTIONS))
FINAL_STATES = {"succeeded", "failed", "cancelled"}
BROWSER_WARNING = (
    "Manual browser use only. This tool never controls X or publishes content."
)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def workspace_path(value: Path | None = None) -> Path:
    if value is not None:
        return value.expanduser().resolve()
    configured = os.environ.get("OYYO_X_HOME")
    if configured:
        return Path(configured).expanduser().resolve()
    return (Path.cwd() / ".oyyo-x").resolve()


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for attempt in range(3):
        try:
            temporary.replace(path)
            return
        except PermissionError:
            if attempt == 2:
                raise
            time.sleep(0.05)


def config_path(root: Path) -> Path:
    return root / "config.json"


def queue_path(root: Path) -> Path:
    return root / "action-queue.json"


def receipts_path(root: Path) -> Path:
    return root / "action-receipts.jsonl"


def draft_index_path(root: Path) -> Path:
    return root / "draft-index.json"


def default_config() -> dict[str, Any]:
    return json.loads((TEMPLATES / "config.json").read_text(encoding="utf-8"))


def initialize_workspace(root: Path) -> dict[str, Any]:
    root.mkdir(parents=True, exist_ok=True)
    created: list[str] = []
    mappings = {
        "config.json": "config.json",
        "profile.md": None,
        "strategy.md": "strategy.md",
        "voice.md": "voice.md",
        "story-bank.md": "story-bank.md",
        "content-log.csv": "content-log.csv",
        "experiments.csv": "experiments.csv",
        "relationship-map.csv": "relationship-map.csv",
        "evidence-ledger.csv": "evidence-ledger.csv",
        "inbound-replies.json": "inbound-replies.json",
    }
    for destination, template in mappings.items():
        path = root / destination
        if path.exists():
            continue
        if template is None:
            path.write_text("# Private X profile notes\n", encoding="utf-8")
        else:
            shutil.copyfile(TEMPLATES / template, path)
        created.append(destination)
    for filename, default in (("action-queue.json", []), ("draft-index.json", {})):
        path = root / filename
        if not path.exists():
            write_json(path, default)
            created.append(filename)
    return {"workspace": str(root), "created": created}


def load_config(root: Path) -> dict[str, Any]:
    config = read_json(config_path(root), default_config())
    if config.get("mode") not in MODES:
        raise ValueError(f"invalid mode in {config_path(root)}")
    if config.get("scope") not in SCOPES:
        raise ValueError(f"invalid scope in {config_path(root)}")
    offset = config.get("timezone_offset_minutes", 0)
    if not isinstance(offset, int) or not -840 <= offset <= 840:
        raise ValueError("timezone_offset_minutes must be an integer from -840 to 840")
    return config


def set_mode(
    root: Path,
    mode: str,
    scope: str,
    account_label: str = "",
    acknowledge_browser_risk: bool = False,
    api_scopes: list[str] | None = None,
    budget_confirmed: bool = False,
) -> dict[str, Any]:
    initialize_workspace(root)
    config = load_config(root)
    if mode == "browser-assisted" and not acknowledge_browser_risk:
        raise ValueError("browser-assisted mode requires --acknowledge-browser-risk")
    config["mode"] = mode
    config["scope"] = scope
    if account_label:
        config["account_label"] = account_label
    if mode == "browser-assisted":
        config.setdefault("browser_assisted", {})["risk_acknowledged"] = True
        config["browser_assisted"]["unattended_loops"] = False
    if mode == "official-api":
        if api_scopes is not None:
            config.setdefault("official_api", {})["granted_scopes"] = sorted(set(api_scopes))
        config.setdefault("official_api", {})["budget_confirmed"] = bool(budget_confirmed)
    config["updated_at"] = utc_now()
    write_json(config_path(root), config)
    return config


def required_scope(action_type: str) -> str:
    if action_type in READ_ACTIONS:
        return "read"
    if action_type in PUBLISH_ACTIONS:
        return "publish"
    return "manage"


def scope_allows(configured: str, required: str) -> bool:
    order = {"read": 0, "publish": 1, "manage": 2}
    return order[configured] >= order[required]


def load_queue(root: Path) -> list[dict[str, Any]]:
    queue = read_json(queue_path(root), [])
    if not isinstance(queue, list):
        raise ValueError(f"queue must be a JSON list: {queue_path(root)}")
    return queue


def save_queue(root: Path, queue: list[dict[str, Any]]) -> None:
    write_json(queue_path(root), queue)


def normalized_text(value: str) -> str:
    return " ".join(value.casefold().split())


def fingerprint(action_type: str, target: str, content: str) -> str:
    payload = "\x1f".join((action_type, normalized_text(target), normalized_text(content)))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def local_date(config: dict[str, Any]) -> str:
    zone = timezone(timedelta(minutes=config.get("timezone_offset_minutes", 0)))
    return datetime.now(timezone.utc).astimezone(zone).date().isoformat()


def enforce_daily_cap(
    config: dict[str, Any], queue: list[dict[str, Any]], action_type: str
) -> None:
    cap = config.get("daily_caps", {}).get(action_type)
    if cap is None:
        return
    today = local_date(config)
    count = sum(
        1
        for action in queue
        if action.get("type") == action_type
        and action.get("local_date") == today
        and action.get("status") != "cancelled"
    )
    if count >= int(cap):
        raise ValueError(f"daily cap reached for {action_type}: {count}/{cap}")


def add_action(
    root: Path,
    action_type: str,
    summary: str,
    target: str = "",
    content: str = "",
    payload_file: str = "",
) -> dict[str, Any]:
    initialize_workspace(root)
    config = load_config(root)
    needed = required_scope(action_type)
    if not scope_allows(config["scope"], needed):
        raise ValueError(
            f"{action_type} needs scope {needed!r}; configured scope is {config['scope']!r}"
        )
    if action_type not in ACTION_TYPES:
        raise ValueError("unknown action type")
    if action_type in {"reply", "quote_post"} and not target.strip():
        raise ValueError("a reply or quote requires a target")
    if payload_file:
        if content:
            raise ValueError("provide content or a payload file, not both")
        # Queue a snapshot. An edited external file cannot silently change an approval.
        content = Path(payload_file).expanduser().read_text(encoding="utf-8")
        payload_file = ""
    if action_type in PUBLISH_ACTIONS and not content.strip() and not payload_file:
        raise ValueError(f"{action_type} requires --content or --payload-file")

    queue = load_queue(root)
    if action_type in PUBLISH_ACTIONS:
        enforce_daily_cap(config, queue, action_type)
        digest = fingerprint(action_type, target, content or payload_file)
        index = read_json(draft_index_path(root), {})
        if digest in index:
            raise ValueError(f"duplicate action content; first queued as {index[digest]}")
    else:
        digest = ""

    read_only = action_type in READ_ACTIONS
    action = {
        "id": uuid.uuid4().hex[:12],
        "created_at": utc_now(),
        "updated_at": utc_now(),
        "local_date": local_date(config),
        "mode": config["mode"],
        "scope": config["scope"],
        "account_label": config.get("account_label", ""),
        "type": action_type,
        "target": target,
        "summary": summary,
        "content": content,
        "payload_file": payload_file,
        "fingerprint": digest,
        "required_scope": needed,
        "status": "ready" if read_only else "pending_approval",
        "approval": None,
    }
    queue.append(action)
    save_queue(root, queue)
    if digest:
        index = read_json(draft_index_path(root), {})
        index[digest] = action["id"]
        write_json(draft_index_path(root), index)
    return action


def find_action(queue: list[dict[str, Any]], action_id: str) -> dict[str, Any]:
    for action in queue:
        if action.get("id") == action_id:
            return action
    raise ValueError(f"unknown action id: {action_id}")


def approval_digest(action: dict[str, Any]) -> str:
    keys = ("id", "type", "target", "content", "summary", "mode", "account_label", "scope", "payload_file")
    payload = json.dumps([action.get(key) for key in keys], ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def check_context(root: Path, action: dict[str, Any]) -> None:
    config = load_config(root)
    if any(config.get(k, "") != action.get(k, "") for k in ("mode", "account_label", "scope")):
        raise ValueError("account, mode or scope changed since queuing")
    if not scope_allows(config["scope"], required_scope(action["type"])):
        raise ValueError("insufficient scope")


def approve_action(root: Path, action_id: str, approved_by: str = "user") -> dict[str, Any]:
    queue = load_queue(root)
    action = find_action(queue, action_id)
    if action["status"] != "pending_approval":
        raise ValueError(f"action {action_id} is {action['status']}, not pending_approval")
    check_context(root, action)
    action["status"] = "approved"
    action["updated_at"] = utc_now()
    action["approval"] = {"approved_at": utc_now(), "approved_by": approved_by, "digest": approval_digest(action)}
    save_queue(root, queue)
    return action


def append_receipt(root: Path, action: dict[str, Any]) -> None:
    receipt = {
        key: action.get(key)
        for key in (
            "id",
            "updated_at",
            "mode",
            "account_label",
            "type",
            "target",
            "summary",
            "status",
            "approval",
            "result_message",
            "receipt_url",
        )
    }
    path = receipts_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(receipt, ensure_ascii=False) + "\n")


def finish_action(
    root: Path,
    action_id: str,
    result: str,
    message: str = "",
    receipt_url: str = "",
) -> dict[str, Any]:
    queue = load_queue(root)
    action = find_action(queue, action_id)
    if action["status"] not in {"ready", "approved"}:
        raise ValueError(
            f"action {action_id} must be ready or approved before finishing; current status is {action['status']}"
        )
    if result not in {"succeeded", "failed"}:
        raise ValueError("invalid result")
    check_context(root, action)
    if action["type"] not in READ_ACTIONS:
        approval = action.get("approval") or {}
        if action["status"] != "approved" or approval.get("digest") != approval_digest(action):
            raise ValueError("approval is missing or the action changed")
    action["status"] = result
    action["updated_at"] = utc_now()
    action["result_message"] = message
    action["receipt_url"] = receipt_url
    save_queue(root, queue)
    append_receipt(root, action)
    return action


def cancel_action(root: Path, action_id: str, message: str = "") -> dict[str, Any]:
    queue = load_queue(root)
    action = find_action(queue, action_id)
    if action["status"] in FINAL_STATES:
        raise ValueError(f"action {action_id} is already final: {action['status']}")
    action["status"] = "cancelled"
    action["updated_at"] = utc_now()
    action["result_message"] = message
    save_queue(root, queue)
    append_receipt(root, action)
    return action


def doctor(root: Path) -> dict[str, Any]:
    initialize_workspace(root)
    config = load_config(root)
    mode = config["mode"]
    checks: list[dict[str, Any]] = [
        {"name": "workspace", "ok": root.exists(), "detail": str(root)},
        {"name": "mode", "ok": True, "detail": mode},
        {"name": "scope", "ok": True, "detail": config["scope"]},
        {"name": "transport", "ok": True, "detail": "local records only, no X connection"},
    ]
    if mode == "manual":
        checks.append({"name": "adapter", "ok": True, "detail": "local drafting and copy/paste"})
    elif mode == "browser-assisted":
        acknowledged = bool(config.get("browser_assisted", {}).get("risk_acknowledged"))
        checks.extend(
            (
                {"name": "risk_acknowledged", "ok": acknowledged, "detail": BROWSER_WARNING},
                {"name": "unattended_loops", "ok": True, "detail": "disabled"},
                {"name": "public_confirmation", "ok": True, "detail": "required per action"},
            )
        )
    else:
        api = config.get("official_api", {})
        token_name = api.get("token_environment_variable", "X_ACCESS_TOKEN")
        checks.extend(
            (
                {
                    "name": token_name,
                    "ok": bool(os.environ.get(token_name)),
                    "detail": "set" if os.environ.get(token_name) else "missing",
                },
                {
                    "name": "api_scopes",
                    "ok": bool(api.get("granted_scopes")),
                    "detail": ", ".join(api.get("granted_scopes", [])) or "none recorded",
                },
                {
                    "name": "api_budget",
                    "ok": bool(api.get("budget_confirmed")),
                    "detail": "confirmed" if api.get("budget_confirmed") else "not confirmed",
                },
            )
        )
    return {"version": VERSION, "config": config, "checks": checks}


def stats(root: Path) -> dict[str, Any]:
    queue = load_queue(root)
    by_status: dict[str, int] = {}
    by_type: dict[str, int] = {}
    for action in queue:
        by_status[action.get("status", "unknown")] = by_status.get(action.get("status", "unknown"), 0) + 1
        by_type[action.get("type", "unknown")] = by_type.get(action.get("type", "unknown"), 0) + 1
    return {"total": len(queue), "by_status": by_status, "by_type": by_type}


def print_result(value: Any, as_json: bool) -> None:
    if as_json or not isinstance(value, list):
        print(json.dumps(value, indent=2, ensure_ascii=False))
        return
    if not value:
        print("No actions.")
        return
    for action in value:
        print(f"{action['id']}  {action['status']:<18} {action['type']:<20} {action['summary']}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="OYYO X local worker")
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("--workspace", type=Path, help="override .oyyo-x workspace")
    parser.add_argument("--json", action="store_true", help="return structured JSON")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="initialize local private state")
    sub.add_parser("doctor", help="check the selected mode")
    sub.add_parser("stats", help="summarize the action queue")

    mode = sub.add_parser("mode", help="show or set the operating mode")
    mode_sub = mode.add_subparsers(dest="mode_command", required=True)
    mode_sub.add_parser("show")
    mode_set = mode_sub.add_parser("set")
    mode_set.add_argument("mode", choices=MODES)
    mode_set.add_argument("--scope", choices=SCOPES, default="read")
    mode_set.add_argument("--account-label", default="")
    mode_set.add_argument("--acknowledge-browser-risk", action="store_true")
    mode_set.add_argument("--api-scope", action="append", default=None)
    mode_set.add_argument("--budget-confirmed", action="store_true")

    action = sub.add_parser("action", help="manage the approval queue")
    action_sub = action.add_subparsers(dest="action_command", required=True)
    add = action_sub.add_parser("add")
    add.add_argument("type", choices=ACTION_TYPES)
    add.add_argument("summary")
    add.add_argument("--target", default="")
    add.add_argument("--content", default="")
    add.add_argument("--payload-file", default="")
    listing = action_sub.add_parser("list")
    listing.add_argument("--status")
    show = action_sub.add_parser("show", help="review the exact queued content and target")
    show.add_argument("action_id")
    approve = action_sub.add_parser("approve")
    approve.add_argument("action_id")
    approve.add_argument("--approved-by", default="user")
    finish = action_sub.add_parser("finish")
    finish.add_argument("action_id")
    finish.add_argument("result", choices=("succeeded", "failed"))
    finish.add_argument("--message", default="")
    finish.add_argument("--receipt-url", default="")
    cancel = action_sub.add_parser("cancel")
    cancel.add_argument("action_id")
    cancel.add_argument("--message", default="")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = workspace_path(args.workspace)
    try:
        if args.command == "init":
            result = initialize_workspace(root)
        elif args.command == "doctor":
            result = doctor(root)
        elif args.command == "stats":
            result = stats(root)
        elif args.command == "mode":
            if args.mode_command == "show":
                initialize_workspace(root)
                result = load_config(root)
            else:
                result = set_mode(
                    root,
                    args.mode,
                    args.scope,
                    account_label=args.account_label,
                    acknowledge_browser_risk=args.acknowledge_browser_risk,
                    api_scopes=args.api_scope,
                    budget_confirmed=args.budget_confirmed,
                )
                if args.mode == "browser-assisted" and not args.json:
                    print(f"WARNING: {BROWSER_WARNING}\n")
        elif args.action_command == "add":
            result = add_action(
                root,
                args.type,
                args.summary,
                args.target,
                args.content,
                args.payload_file,
            )
        elif args.action_command == "list":
            result = load_queue(root)
            if args.status:
                result = [item for item in result if item.get("status") == args.status]
        elif args.action_command == "show":
            result = find_action(load_queue(root), args.action_id)
        elif args.action_command == "approve":
            result = approve_action(root, args.action_id, args.approved_by)
        elif args.action_command == "finish":
            result = finish_action(root, args.action_id, args.result, args.message, args.receipt_url)
        elif args.action_command == "cancel":
            result = cancel_action(root, args.action_id, args.message)
        else:
            return 2
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print_result(result, args.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
