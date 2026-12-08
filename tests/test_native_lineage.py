# Prepared by Luftballon (AI assistant), at QP's direction.
"""Check case continuity against Hermes's profile-local persistence API."""

import importlib.util

import pytest

from native_test_support import run_native


def test_compaction_carries_the_case_forward_once(tmp_path):
    if importlib.util.find_spec("persistence_assembly") is None:
        pytest.skip("Hermes persistence interface unavailable; legacy path tested separately")

    result = run_native(tmp_path, r'''
import json
from hermes_constants import get_hermes_home
from hermes_cli.plugins import get_plugin_manager, invoke_hook
from model_tools import handle_function_call
from persistence_assembly import open_persistence, profile_scope
from persistence.conversation.sessions import NewSession

get_plugin_manager().discover_and_load()
store = open_persistence(profile_scope(home=get_hermes_home()), eager=True)
store.sessions.create(NewSession(session_id="root", source="cli"))

def case_tool(session_id, **args):
    payload = {"calls": [{"name": "epistemic_model", "arguments": args}]}
    return json.loads(handle_function_call("tool_call", payload, session_id=session_id))

opened = case_tool("root", operation="open", case_id="continuity", top_unknown="Does the case carry forward?")
assert opened["case"]["session_id"] == "root"
store.sessions.end("root", "compression")
store.sessions.create(NewSession(session_id="child", source="cli", parent_session_id="root"))
for _ in range(2):
    invoke_hook("pre_llm_call", session_id="child")
shown = case_tool("child", operation="show")
assert shown["case"]["session_id"] == "child", shown
assert shown["case"]["case_id"] == "continuity"
from epistemic_harness import plugin
assert sum(e["type"] == "session_migrated" for e in plugin._get_harness().store.list_events("continuity")) == 1
print("RESULT=" + json.dumps({"migrated": True}))
''', separate_state=True)
    assert result == {"migrated": True}
