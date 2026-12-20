"""Entry point that runs INSIDE the sandbox container only.

Invoked as ``python -m controller.sandbox_worker <tool_id>`` by
controller.sandbox. Calls the reviewed real adapter with the container's
tmpfs workspace and prints one JSON line with the result. This module must
never be invoked on the host to run a real adapter.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(json.dumps({"error": "usage: sandbox_worker <tool_id>"}))
        return 2
    tool_id = argv[1]
    # Imported here so merely importing this module runs nothing.
    from controller.offensive_executor import ADAPTERS, REAL_ADAPTERS
    from controller.offensive_registry import get_tool

    tool = get_tool(tool_id)
    if not tool.adapter or tool.adapter not in REAL_ADAPTERS:
        print(json.dumps({"error": f"No reviewed real adapter for {tool_id}"}))
        return 3
    workspace = Path("/workspace")
    workspace.mkdir(parents=True, exist_ok=True)
    try:
        result = ADAPTERS[tool.adapter](workspace) or {}
    except Exception as exc:  # adapter failure inside the container is data
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}",
                          "adapter": tool.adapter}))
        return 1
    result.setdefault("real_code_executed", True)
    result["adapter"] = tool.adapter
    print(json.dumps(result, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
