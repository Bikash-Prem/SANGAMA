"""Replay scripted IVR dialogues (Kannada and English text) without a phone line.

    python -m voice.simulator sim/scenarios/voice_kn.json

A scenario is {"caller": "+91...", "direction": "outbound", "steps": [{"digits": "1"}, {"speech": "ಅರವತ್ತು",
"confidence": 0.62}, ...]}. The transcript shows exactly what the caller would hear.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from voice.flow import CallEvent, VoiceFlow


def replay(flow: VoiceFlow, scenario: dict, call_ref: str = "sim-call") -> list[dict]:
    caller, direction = scenario["caller"], scenario.get("direction", "outbound")
    out = []
    p = flow.handle(call_ref, caller, CallEvent(), direction)
    out.append({"ivr": p.say, "state": p.state})
    for step in scenario["steps"]:
        if p.end:
            break
        ev = CallEvent(digits=step.get("digits"), speech_text=step.get("speech"),
                       speech_confidence=step.get("confidence"),
                       audio=step["audio"].encode() if "audio" in step else None)
        out.append({"caller": step})
        p = flow.handle(call_ref, caller, ev, direction)
        out.append({"ivr": p.say, "state": p.state, **({"data": p.data} if p.data else {})})
    return out


def main() -> None:  # pragma: no cover - CLI over the synthetic demo world
    from tests.helpers import World
    from db.seed import seed_catalog
    from tests.helpers import COORD

    w = World()
    seed_catalog(w.svc)
    scenario = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    w.svc.register_maker(COORD, "maker1", "Demo maker", "channapatna", language=scenario.get("language", "kn"),
                         consents={"phone": True}, phone=scenario["caller"], idem_key="sim")
    for line in replay(VoiceFlow(w.svc), scenario):
        print(("IVR    > " + line["ivr"]) if "ivr" in line else ("CALLER < " + json.dumps(line["caller"], ensure_ascii=False)))
    print("(synthetic simulation, not field data)")


if __name__ == "__main__":  # pragma: no cover
    main()
