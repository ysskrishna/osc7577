"""Spec rev 0.6 examples, token dummy-token-replace-me (each mac is the spec's real hash)."""

import pytest

from osc7577 import Ignored, Rejected, build_body, compute_mac, encode, verify

TOKEN = "dummy-token-replace-me"
T0 = 1795543200
NVIM = ["nvim", "-S", "/home/user/.local/state/nvim/sessions/8f2c1d.vim"]


def test_nvim_report_matches_spec():
    seq = encode(token=TOKEN, pid=74877, time=T0, argv=NVIM)
    assert seq == (
        "\x1b]7577;pid=74877:time=1795543200:argv=bnZpbQ==,LVM=,"
        "L2hvbWUvdXNlci8ubG9jYWwvc3RhdGUvbnZpbS9zZXNzaW9ucy84ZjJjMWQudmlt"
        ":mac=9dbb99bfb856749a87563839d7ce9062818d78cf25909db93f309e0cd3b1909b\x1b\\"
    )


def test_clear_matches_spec():
    seq = encode(token=TOKEN, pid=74877, time=T0, clear=True)
    assert seq.endswith(":mac=c30603369f98fef581a4098be889175b0c74f0641e49f8b25f4326cb38f97c93\x1b\\")


def test_resume_wrap_matches_spec():
    seq = encode(token=TOKEN, pid=90412, time=T0, argv=["resume-wrap", "ssh", "devbox"])
    assert "argv=cmVzdW1lLXdyYXA=,c3No,ZGV2Ym94" in seq
    assert seq.endswith(":mac=e76149d0ba54a83570ffab0583867dacdfa23928ba9d18604f0badea88b62b65\x1b\\")


def test_mac_text_example():
    import hashlib
    body = "pid=74877:time=1795543200:clear=1"
    assert compute_mac(body, TOKEN) == hashlib.sha256(f"{body}:{TOKEN}".encode()).hexdigest()


def test_roundtrip_verify():
    seq = encode(token=TOKEN, pid=74877, time=T0, argv=NVIM, cwd="/home/user")
    rep = verify(seq, TOKEN, now=T0)
    assert rep.argv == NVIM and rep.cwd == "/home/user" and rep.pid == 74877


def test_token_never_in_output():
    seq = encode(token=TOKEN, pid=1, time=T0, argv=["vim"])
    assert TOKEN not in seq


def _with_mac(head):
    return f"{head}:mac={compute_mac(head, TOKEN)}"


@pytest.mark.parametrize(
    "body,exc",
    [
        ("pid=74877:time=T:argv=bnZpbQ==:mac=" + "0" * 64, Ignored),
        ("pid=74877:time=T:argv=bnZpbQ==", Ignored),
        ("pid=74877:time=1000000000:argv=bnZpbQ==:MAC", Ignored),
        ("pid=74877:argv=bnZpbQ==:MAC", Ignored),
        ("pid=74877:time=T:argv=Li9ydW4uc2g=:MAC", Rejected),
        ("pid=74877:time=T:argv=bnZpbQ==:clear=1:MAC", Rejected),
        ("pid=74877:time=T:argv=bnZpbQ==:cwd=cHJvamVjdA==:MAC", Rejected),
        ("pid=74877:time=T:argv=bnZpbQ==:need=later:MAC", Rejected),
        ("pid=74877:time=T:argv=:MAC", Rejected),
        ("pid=74877:pid=1:time=T:argv=bnZpbQ==:MAC", Rejected),
    ],
)
def test_invalid_table(body, exc):
    body = body.replace("time=T", f"time={T0}")
    if body.endswith(":MAC"):
        body = _with_mac(body[: -len(":MAC")])
    with pytest.raises(exc):
        verify(body, TOKEN, now=T0)


def test_mac_not_last_is_ignored():
    head = f"pid=74877:time={T0}:argv=bnZpbQ=="
    mac = compute_mac(head, TOKEN)
    with pytest.raises(Ignored):
        verify(f"mac={mac}:{head}", TOKEN, now=T0)


def test_unknown_key_ignored():
    rep = verify(_with_mac(f"pid=7:time={T0}:argv=bnZpbQ==:later=x"), TOKEN, now=T0)
    assert rep.argv == ["nvim"] and rep.extra == {"later": "x"}


def test_unpadded_base64_ok():
    rep = verify(_with_mac(f"pid=7:time={T0}:argv=bnZpbQ,LVM"), TOKEN, now=T0)
    assert rep.argv == ["nvim", "-S"]


def test_empty_inner_argument_kept():
    seq = encode(token=TOKEN, pid=7, time=T0, argv=["printf", "", "x"])
    assert verify(seq, TOKEN, now=T0).argv == ["printf", "", "x"]


def test_bel_terminator():
    seq = encode(token=TOKEN, pid=7, time=T0, argv=["vim"], terminator="\x07")
    assert verify(seq, TOKEN, now=T0).argv == ["vim"]


def test_build_body_has_no_mac():
    assert build_body(pid=5, time=T0, clear=True) == f"pid=5:time={T0}:clear=1"


def test_lazygit_cwd_matches_spec():
    seq = encode(token=TOKEN, pid=74877, time=T0, argv=["lazygit"], cwd="/home/user/src/project")
    assert seq == (
        "\x1b]7577;pid=74877:time=1795543200:argv=bGF6eWdpdA==:cwd=L2hvbWUvdXNlci9zcmMvcHJvamVjdA=="
        ":mac=35cb909805c380336efd3689a125acc774a9dec8422a1d21492ebec06ca758e1\x1b\\"
    )
    assert verify(seq, TOKEN, now=T0).cwd == "/home/user/src/project"
