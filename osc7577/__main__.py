"""CLI: osc7577 report|clear|wrap|claude-hook."""

import argparse
import os
import sys

from osc7577.encode import ReportError
from osc7577.terminal import clear, report, scrub_env


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="osc7577", description="Program Resume Protocol (OSC 7577) helper")
    sub = parser.add_subparsers(dest="cmd", required=True)
    rep = sub.add_parser("report", help="report a resume command")
    rep.add_argument("--pid", type=int, default=None, help="owning pid (default: the parent shell)")
    rep.add_argument("--cwd", default=None)
    rep.add_argument("command", nargs=argparse.REMAINDER)
    clr = sub.add_parser("clear", help="remove the record")
    clr.add_argument("--pid", type=int, default=None)
    wrap = sub.add_parser("wrap", help="report 'osc7577 wrap CMD...' then exec CMD without the token")
    wrap.add_argument("command", nargs=argparse.REMAINDER)
    sub.add_parser("claude-hook", help="Claude Code SessionStart/SessionEnd hook (reads JSON on stdin)")
    args = parser.parse_args(argv)

    if args.cmd == "claude-hook":
        from osc7577.claude_hook import main as hook_main
        return hook_main()

    command = [a for a in getattr(args, "command", [])]
    if command and command[0] == "--":
        command = command[1:]
    try:
        if args.cmd == "report":
            if not command:
                parser.error("report needs a command after --")
            ok = report(command, cwd=args.cwd or os.getcwd(), pid=args.pid or os.getppid())
            return 0 if ok else 3
        if args.cmd == "clear":
            return 0 if clear(pid=args.pid or os.getppid()) else 3
        if args.cmd == "wrap":
            if not command:
                parser.error("wrap needs a command after --")
            try:
                report(["osc7577", "wrap", *command], cwd=os.getcwd(), pid=os.getpid())
            except ReportError as exc:
                print(f"osc7577: not reported: {exc}", file=sys.stderr)
            os.execvpe(command[0], command, scrub_env())
    except ReportError as exc:
        print(f"osc7577: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
