#!/usr/bin/env python3
"""Instantiate the intake fragment; candidate-specific config stays outside the skill."""
import argparse
import json
import re
from pathlib import Path


def create_intake(config_path: Path, output_path: Path, stage: str = "intake") -> None:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(config, dict) or config.get("mode") not in {"debug", "setup"}:
        raise ValueError("mode must be debug or setup")
    if not isinstance(config.get("session_key"), str) or not 1 <= len(config["session_key"]) <= 200:
        raise ValueError("session_key must contain 1-200 characters")
    if not isinstance(config.get("cv_name", ""), str) or len(config.get("cv_name", "")) > 512:
        raise ValueError("cv_name must be a display name of at most 512 characters")
    if not isinstance(config.get("defaults", {}), dict):
        raise ValueError("defaults must be an object")
    safe = {key: config[key] for key in ("mode", "session_key", "cv_name", "defaults") if key in config}
    payload = json.dumps(safe, ensure_ascii=False, separators=(",", ":"))
    if len(payload.encode("utf-8")) > 15000:
        raise ValueError("configuration is too large")
    # Keep embedded data inert, including user text containing an HTML end tag.
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    filename = {"intake": "intake-form.html", "review": "next-step.html"}[stage]
    template = Path(__file__).resolve().parents[1] / "assets" / filename
    fragment = template.read_text(encoding="utf-8")
    pattern = r'(<script type="application/json" data-config>).*?(</script>)'
    rendered, replacements = re.subn(pattern, lambda match: match[1] + payload + match[2], fragment, flags=re.S)
    if replacements != 1:
        raise ValueError("template must contain exactly one configuration block")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(rendered, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--stage", choices=["intake", "review"], default="intake")
    args = parser.parse_args()
    create_intake(args.config, args.output, args.stage)
