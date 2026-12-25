from pathlib import Path
import os, json

ROOT = Path(__file__).resolve().parent


def locate(key, mask, sub):
    return (
        Path(os.environ[key])
        if key in os.environ
        else next(ROOT.parents[1].glob(mask)) / sub
    )


def vision():
    return locate("VISION_ROOT", "工单03-1-*", "vision-inspection")


def sound():
    return locate("AUDIO_ROOT", "工单03-2-*", "audio-inspection")


def data():
    return (
        Path(os.environ["PUMP_DATA"])
        if "PUMP_DATA" in os.environ
        else locate("MVP_ROOT", "工单02-*", "industrial-qc-mvp") / "datasets"
    )


def read(path):
    return json.loads(Path(path).read_text("utf8"))


def save(path, obj):
    Path(path).write_text(
        json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False), "utf8"
    )


cfg = read(ROOT / "configs/run.json")
