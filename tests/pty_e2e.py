import os, pty, sys
from osc7577 import verify
tok="AbCdEfGhIjKlMnOpQrStUv_-12"
pid, fd = pty.fork()
if pid == 0:
    os.environ["OSC7577_TOKEN"]=tok
    os.execvp(sys.executable,[sys.executable,"-m","osc7577","wrap","--","sh","-c","echo child-token=${OSC7577_TOKEN:-none}"])
out=b""
while True:
    try: d=os.read(fd,4096)
    except OSError: break
    if not d: break
    out+=d
os.waitpid(pid,0)
s=out.decode()
start=s.index("\x1b]7577;"); end=s.index("\x1b\\",start)+2
rep=verify(s[start:end],tok)
print("argv",rep.argv,"cwd",rep.cwd,"pid_matches",rep.pid==pid)
print("rest",repr(s[end:].strip()))
