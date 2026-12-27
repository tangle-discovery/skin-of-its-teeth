"""On the small computer this was made on, only a few heavy programs could run at once and the others waited here. On your own computer nothing waits."""
import contextlib, subprocess, sys
@contextlib.contextmanager
def slot(kind='geo'): yield
def hold(kind): return
if __name__ == '__main__': sys.exit(subprocess.call(sys.argv[2:]))      # python slot.py render CMD...   just runs CMD
