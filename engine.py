"""
engine.py — 配管検証用スタブ（測定デモ版）
==========================================
※これは本物の計測ではありません。撮影画像のハッシュから疑似的に値を作ります。
  ・同じ写真 → 同じ値、違う写真 → 違う値（「毎回違う数値が出る」を満たすため）
  ・本番では、このファイルを検証済みの実 engine.py に差し替えてください。
    （server.py 側は変更不要。measure_feet(image_path) の戻り値契約は同じ）

戻り値契約:
  measure_feet(image_path) -> {
    "left":  {"length_mm": float, "width_mm": float},
    "right": {"length_mm": float, "width_mm": float}
  }
"""
import hashlib


def measure_feet(image_path: str) -> dict:
    with open(image_path, "rb") as f:
        data = f.read()
    h = int(hashlib.sha256(data).hexdigest(), 16)

    # 子どもの足を想定した妥当な範囲で、画像ごとに変動させる（疑似値）
    base_len = 140 + (h % 90)          # 足長 140〜229mm（14.0〜22.9cm 相当）
    lr_diff = (h // 7) % 5             # 左右差 0〜4mm
    left_len = float(base_len)
    right_len = float(base_len - lr_diff)

    left_wid = round(56 + (h % 14) * 0.6, 1)   # 足幅 56.0〜63.8mm
    right_wid = round(max(50.0, left_wid - 0.4), 1)

    return {
        "left":  {"length_mm": left_len,  "width_mm": left_wid},
        "right": {"length_mm": right_len, "width_mm": right_wid},
    }
