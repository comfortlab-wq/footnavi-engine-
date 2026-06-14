"""
FOOTNAVI 実測API（IFMEデモ用）— HTTPラッパー
================================================
POST /analyze-size?partner=ifme
  受信: {"base64": <画像>, "gender", "ageGroup"(=成長段階), "need", "ageMonths"}
  返却: {
    "ok": true,
    "left":  {"length_mm": float, "width_mm": float},
    "right": {"length_mm": float, "width_mm": float},
    "rec_size_cm": float,
    "rec_size_range": str,     # 例 "16.0〜16.5cm"
    "width_label": str,        # 例 "2E"
    "allowance_mm": int        # 成長段階のつま先ゆとり
  }

計測の実体は engine.py（あなたの検証済みパイプライン）。本ファイルは計測しない。
─────────────────────────────────────────────
engine.py は次の関数を1つ公開してください：

    def measure_feet(image_path: str) -> dict:
        return {
            "left":  {"length_mm": <float>, "width_mm": <float>},
            "right": {"length_mm": <float>, "width_mm": <float>},
            # 任意: "rec_size_cm": <float>, "width_label": "<2E等>"
        }

※ 関数名や戻り値が違う場合は engine.py を共有してください。本ラッパーをそれに合わせます
  （ここで推測の計測ロジックは書きません。実測は engine.py が唯一の実体）。
"""
import base64, os, tempfile, traceback
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

try:
    import engine  # ← あなたの検証済み engine.py を同じフォルダに置く
    _ENGINE_ERR = None
except Exception as e:  # 起動はさせ、/ で状態を見せる
    engine = None
    _ENGINE_ERR = repr(e)

app = FastAPI(title="footnavi-analyze-size")

# IFMEページ（footnavi-ifme.pages.dev）からの呼び出しを許可（デモは全許可）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=False,
    allow_methods=["*"], allow_headers=["*"],
)

# 成長段階ごとのつま先ゆとり（mm）
ALLOWANCE_MM = {"first": 4, "toddler": 5, "kids": 7, "junior": 9}

def wize_label(width_mm):
    """暫定の幅表記（サーバ確定表で置換予定）。engine が width_label を返せばそちらを優先。"""
    if width_mm is None:
        return "—"
    table = [("E", 56), ("2E", 60), ("3E", 64), ("4E", 68)]
    g = "E以下"
    for k, v in table:
        if width_mm >= v:
            g = k
    return g

@app.get("/")
def health():
    return {"ok": True, "service": "footnavi-analyze-size", "engine_loaded": engine is not None, "engine_error": _ENGINE_ERR}

@app.post("/analyze-size")
async def analyze_size(request: Request):
    if engine is None:
        return JSONResponse({"ok": False, "error": "engine.py not loaded: " + str(_ENGINE_ERR)})

    try:
        body = await request.json()
    except Exception:
        body = {}

    b64 = body.get("base64") or body.get("image") or ""
    if "," in b64:                      # dataURL（"data:image/jpeg;base64,...."）対策
        b64 = b64.split(",", 1)[1]
    if not b64:
        return JSONResponse({"ok": False, "error": "no image"})

    try:
        raw = base64.b64decode(b64)
    except Exception as e:
        return JSONResponse({"ok": False, "error": "bad base64: " + str(e)})

    path = None
    try:
        fd, path = tempfile.mkstemp(suffix=".jpg")
        with os.fdopen(fd, "wb") as f:
            f.write(raw)
        # ============ 実測（engine.py が唯一の実体） ============
        m = engine.measure_feet(path)
        # =======================================================
    except Exception as e:
        return JSONResponse({"ok": False, "error": "measure failed: " + str(e),
                             "trace": traceback.format_exc()})
    finally:
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass

    L = (m.get("left") or {})
    R = (m.get("right") or {})
    Llen, Lwid = L.get("length_mm"), L.get("width_mm")
    Rlen, Rwid = R.get("length_mm"), R.get("width_mm")

    lens = [v for v in (Llen, Rlen) if v is not None]
    if not lens:
        return JSONResponse({"ok": False, "error": "engine returned no length", "raw": m})

    big_len = max(lens)
    wids = [v for v in (Lwid, Rwid) if v is not None]
    big_wid = max(wids) if wids else None

    # 推奨サイズ：engine が返せば優先。無ければ IFME 方式（表記サイズ＝足長, 0.5cm刻み）。
    rec = m.get("rec_size_cm")
    if rec is None:
        rec = round(big_len / 10 * 2) / 2
    rec = float(rec)
    rng = "%.1f〜%.1fcm" % (rec, rec + 0.5)

    stage = body.get("ageGroup") or body.get("stage") or "kids"
    allow = ALLOWANCE_MM.get(stage, 5)
    wlab = m.get("width_label") or wize_label(big_wid)

    def r1(x):
        return round(float(x), 1) if x is not None else None

    return JSONResponse({
        "ok": True,
        "left":  {"length_mm": r1(Llen), "width_mm": r1(Lwid)},
        "right": {"length_mm": r1(Rlen), "width_mm": r1(Rwid)},
        "rec_size_cm": rec,
        "rec_size_range": rng,
        "width_label": wlab,
        "allowance_mm": allow,
    })
