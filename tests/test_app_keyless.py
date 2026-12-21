"""The app stays keyless: its modules load without the engine (agent, pipeline, demo, notes) or a model."""
import os
import subprocess
import sys

from sdm.paths import ROOT

CHECK = """
import sys
sys.path[:0] = ["src", "app"]
import ui, render, timeline  # noqa: F401
bad = [m for m in ("sdm.agent", "sdm.pipeline", "sdm.demo", "sdm.mitigation", "fastembed", "pydantic_ai")
       if m in sys.modules]
print(",".join(bad) or "clean")
"""


def test_app_modules_load_without_engine_or_key():
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    out = subprocess.run([sys.executable, "-c", CHECK], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip().splitlines()[-1] == "clean"


def test_no_page_imports_the_engine_at_module_level():
    for path in (ROOT / "app").rglob("*.py"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith(("import ", "from ")):
                assert not any(m in line for m in ("sdm.agent", "sdm.pipeline", "sdm.demo", "sdm import agent",
                                                    "sdm import pipeline", "sdm import demo")), (path, line)
