from .association import associate, cfg


def weighted(v, a):
    if not v or not a:
        return None
    def weight(signal):
        if signal.manual_review or signal.reasons or (signal.confidence or 0)<cfg["min_confidence"]:
            return 0
        return signal.confidence
    x = cfg["visual_prior"] * weight(v)
    y = (1 - cfg["visual_prior"]) * weight(a)
    if x + y == 0:
        return None
    return {
        "score": (x * v.score + y * a.score) / (x + y),
        "visual_weight": x / (x + y),
        "audio_weight": y / (x + y),
    }


def decide(e, registry=None):
    associate(e, registry)
    v, a, m = e.visual, e.audio, e.measurement
    reasons = []
    if m is None:
        ms = "UNKNOWN"
        reasons.append("缺少关键尺寸")
    else:
        ms = "OK" if m.tolerance_min_mm <= m.measured_mm <= m.tolerance_max_mm else "NG"

    def usable(x):
        return bool(
            x
            and not x.manual_review
            and not x.reasons
            and x.confidence is not None
            and x.confidence >= cfg["min_confidence"]
        )

    for x, label in [(v, "视觉"), (a, "音频")]:
        if not x:
            reasons.append("缺少" + label)
        elif not usable(x):
            reasons.append(label + "低置信或上游拒识")
    vn = bool(v and v.status == "NG")
    an = bool(a and a.status == "ABNORMAL")
    conflict = bool(v and a and vn != an)
    if conflict:
        reasons.append("视觉与音频结论冲突")
    if ms == "NG":
        rule, status = "R1 关键尺寸超差", "NG"
    elif vn and usable(v):
        rule, status = ("R2 双模态异常" if an else "R3 视觉缺陷拦截"), "NG"
    elif reasons or an:
        rule, status = "R4 证据待核", "REVIEW"
    else:
        rule, status = "R5 三项通过", "OK"
    return dict(
        inspection_id=e.inspection_id,
        pairing_type=e.pairing_type,
        pair_version=e.pair_version,
        rule_version=cfg["rule_version"],
        quality_status=status,
        visual_status=v.status if v else "MISSING",
        audio_status=a.status if a else "MISSING",
        measurement_status=ms,
        conflict_detected=conflict,
        manual_review=bool(reasons),
        review_reason=" / ".join(reasons),
        rule=rule,
        weighted=weighted(v, a),
        raw=e.model_dump(mode="json"),
    )
