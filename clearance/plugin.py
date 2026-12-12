"""Checkpoint Charlie for any Python agent framework, not just MCP.

Wrap the plain Python functions you hand to LangChain, the OpenAI Agents SDK,
LlamaIndex, CrewAI or your own loop. Every call crosses the checkpoint first:

    from clearance.plugin import Border, Refused

    border = Border(granted="SECRET", spend_limit=500)

    @border.tool(powers=["READ_UNTRUSTED"])
    def fetch_url(url): ...

    @border.tool(powers=["SEND_OUT"])
    def send_email(to, subject, body): ...

    # then register fetch_url / send_email with your framework as usual
    # (for decorators such as @function_tool or @tool, put @border.tool underneath).

A refused call raises Refused (a PermissionError), which frameworks hand back
to the model as a tool error, so the agent is told why. Leave powers out and
they are worked out from the function's name and docstring, as in vetting.
No dependencies.
"""
import functools
import inspect

from .checkpoint import Checkpoint


class Refused(PermissionError):
    """The checkpoint refused this tool call."""

    def __init__(self, crossing):
        self.crossing = crossing
        super().__init__("Double-O Trust checkpoint refused %s: %s (needs %s, holds %s)"
                         % (crossing["tool"], crossing["why"], crossing["needs"], crossing["granted"]))


class Border:
    def __init__(self, granted="OFFICIAL", approver=None, **checkpoint_options):
        self.checkpoint = Checkpoint(granted=granted, approver=approver, **checkpoint_options)

    def tool(self, fn=None, *, name=None, powers=None, source_arg=None):
        """Decorator: put a tool behind the checkpoint. powers: list of capability classes."""
        def wrap(f):
            tool_name = name or f.__name__
            cp = self.checkpoint
            cp._desc[tool_name] = inspect.getdoc(f) or ""
            if powers:
                cp._classes[tool_name] = set(powers)
            sig = inspect.signature(f)

            @functools.wraps(f)
            def guarded(*args, **kwargs):
                bound = sig.bind_partial(*args, **kwargs)
                call_args = {k: v for k, v in bound.arguments.items() if k not in ("self", "cls")}
                decision, crossing = cp.cross(tool_name, call_args)
                if decision != "allow":
                    raise Refused(crossing)
                out = f(*args, **kwargs)
                src = call_args.get(source_arg) if source_arg else (call_args.get("url") or call_args.get("path"))
                cp.observe(tool_name, out if isinstance(out, str) else repr(out), source=str(src or tool_name))
                return out

            guarded.checkpoint = cp
            return guarded

        return wrap(fn) if fn is not None else wrap

    @property
    def ledger(self):
        return self.checkpoint.ledger
