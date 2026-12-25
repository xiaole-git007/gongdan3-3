import os, sys, webbrowser, threading, time, urllib.request
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)
url = "http://127.0.0.1:8333/"


def online():
    try:
        with urllib.request.urlopen(url + "api/v1/report", timeout=2) as r:
            return b"controlled-v1" in r.read()
    except OSError:
        return False


def browse():
    for i in range(40):
        if online():
            webbrowser.open(url)
            return
        time.sleep(0.5)


if __name__ == "__main__":
    if online():
        webbrowser.open(url)
    else:
        import uvicorn

        if "--quiet" not in sys.argv:
            threading.Thread(target=browse, daemon=True).start()
        uvicorn.run("src.api:app", host="127.0.0.1", port=8333)
