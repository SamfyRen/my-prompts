"""Transactional, thread-local image production ledger. Receive one JSON object via stdin."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import uuid


CATEGORIES = {"character", "prop", "portrait", "scene"}
CHECKS = ("subject", "identity", "layout", "materials", "extras", "version")
ATTEMPT_LIMIT = 3


def require(condition, message):
    if not condition:
        raise ValueError(message)


def string(value, name):
    require(isinstance(value, str) and bool(value.strip()), f"Missing or invalid {name}")
    return value.strip()


def refs_for(asset, refs):
    require(isinstance(refs, list), "refs must be a list")
    result = []
    for item in refs:
        require(isinstance(item, dict), "Invalid reference")
        ref = string(item.get("ref"), "ref")
        origin = string(item.get("origin"), "origin")
        scope = string(item.get("scope"), "scope")
        if origin != asset:
            require(item.get("authorized") is True, "Cross-asset reference requires explicit authorization")
            if scope not in {"identity", "full"}:
                require(item.get("isolated") is True, "Isolate the authorized detail before referencing another asset")
        result.append({"ref": ref, "origin": origin, "scope": scope,
                       "isolated": item.get("isolated") is True})
    return result


def new_slot(number, variant):
    return {"slot": number, "variant": variant, "state": "pending", "edits": [],
            "base": None, "accepted": None, "refs": None, "attempt": None,
            "corrections": [], "failures": 0}


def get_slot(asset, number):
    require(type(number) is int and 1 <= number <= len(asset["slots"]), "Slot outside this asset")
    return asset["slots"][number-1]


def summary(data, key):
    asset = data["assets"][key]
    return {"status": "state", "active": data["active"] == key, "asset": key,
            "category": asset["category"], "complete": all(s["state"] == "accepted" for s in asset["slots"]),
            "rules": effective_rules(data, asset["category"]), "notices": asset.get("notices", []),
            "slots": [{k: s[k] for k in ("slot", "state", "accepted")} for s in asset["slots"]]}


def effective_rules(data, category):
    result = {}
    for rule in data.get("rules", []):
        if rule["scope"] in {"global", category}:
            result[rule["key"]] = rule["value"]
    return result


def notice(asset, event, slot, reason):
    notices = asset.setdefault("notices", [])
    record = {"event": event, "slot": slot, "reason": reason}
    if record not in notices:
        notices.append(record)


def review_context(data, key, slot):
    asset = data["assets"][key]
    siblings = [s["accepted"] for s in asset["slots"] if s is not slot and s["accepted"]]
    # Negative comparators are returned solely to the reviewer, never a generation input.
    others = []
    if asset["category"] in {"portrait", "character"}:
        named = asset.get("compare_with", [])
        candidates = list(dict.fromkeys(named + list(reversed(data["assets"]))))
        for other in candidates:
            record = data["assets"].get(other, {})
            if other == key or record["category"] not in {"portrait", "character"}:
                continue
            images = [s["accepted"] for s in record["slots"] if s["accepted"]]
            if images:
                others.append({"asset": other, "images": images})
            if len(others) >= max(2, len(named)):
                break
    return {"siblings": siblings, "other_assets_for_comparison_only": others}


def switch(data, key):
    old = data["active"]
    if old and old != key:
        for slot in data["assets"][old]["slots"]:
            if slot["state"] == "generating":
                slot.update(state="pending", attempt=None)
    data["active"] = key


def blocked(asset, ref=None, pixel=None):
    return ((ref is not None and ref in asset.get("banned_refs", []))
            or (pixel is not None and pixel in asset.get("banned_pixels", [])))


def evidence(item):
    require(isinstance(item, dict), "Visual review requires observed checks")
    return {name: string(value, name) for name, value in item.items() if name in CHECKS}


def retire(asset, image):
    for name, key in [("banned_pixels", "pixel_id"), ("banned_refs", "ref")]:
        banned = asset.setdefault(name, [])
        if image[key] not in banned:
            banned.append(image[key])


def cancel_others(asset, slot):
    for other in asset["slots"]:
        if other is not slot and other["state"] in {"generating", "review"}:
            other.update(attempt=None, state="pending")


def revoke_dependencies(asset, bad_ref):
    pending = [bad_ref]
    while pending:
        ref = pending.pop()
        for s in asset["slots"]:
            current = s["accepted"] or s["base"]
            if current and ref in s.get("sources", []):
                pending.append(current["ref"])
                retire(asset, current)
                s.update(accepted=None, base=None, attempt=None, state="pending", sources=[], failures=0)
                notice(asset, "invalidated", s["slot"], "依赖已失效的图片，需要重新核验或生成")


def rebuild(asset, slot, repair=None):
    slot["failures"] += 1
    if repair and repair not in slot["corrections"]:
        slot["corrections"].append(repair)
    held = slot["failures"] >= ATTEMPT_LIMIT
    slot.update(attempt=None, state="held" if held else "pending")
    asset["priority"] = slot["slot"]
    return {"status": "held" if held else "rebuild", "slot": slot["slot"]}


def clean_input(data, key, asset, slot):
    chosen = slot["refs"] if slot["refs"] is not None else asset["refs"]
    # A required source that was explicitly rejected cannot silently become a guess.
    require(not any(blocked(asset, ref=r["ref"]) for r in chosen),
            "A required reference was quarantined; replace it via edit.refs before proceeding")
    base = slot["base"]
    if base and blocked(asset, base["ref"], base["pixel_id"]):
        base = None
    portrait = None
    mode = asset["identity_mode"]
    if mode == "same" and slot["slot"] > 1 and not any(r["scope"] in {"identity", "full"} for r in chosen):
        anchor = asset["slots"][0]["accepted"]
        if anchor and not blocked(asset, anchor["ref"], anchor["pixel_id"]):
            portrait = anchor
    return {"asset": key, "category": asset["category"], "brief": asset["brief"],
            "variant": slot["variant"], "slot": slot["slot"], "refs": chosen, "base": base,
            "series_identity": portrait, "edits": slot["edits"], "corrections": slot["corrections"],
            "rules": effective_rules(data, asset["category"]), "identity_mode": mode}


def dispatch(data, req):
    op = string(req.get("op"), "op")
    if op == "fingerprint":
        digest = hashlib.sha256()
        with Path(string(req.get("path"), "path")).open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return {"status": "fingerprinted", "pixel_id": "sha256:" + digest.hexdigest()}
    if op == "list":
        return {"status": "assets", "active": data["active"], "assets": list(data["assets"])}
    if op == "rule":
        scope = string(req.get("scope"), "scope")
        require(scope == "global" or scope in CATEGORIES, "Rule scope must be global or a category")
        name = string(req.get("key"), "key")
        require("value" in req, "Supply a rule value or null to remove it")
        value = req["value"]
        if value is not None:
            value = string(value, "value")
        rules = data.setdefault("rules", [])
        rules[:] = [r for r in rules if (r["scope"], r["key"]) != (scope, name)]
        if value is not None:
            rules.append({"scope": scope, "key": name, "value": value})
        for a in data["assets"].values():
            if scope in {"global", a["category"]}:
                for s in a["slots"]:
                    if s["state"] in {"generating", "review"}:
                        s.update(attempt=None, state="pending")
        return {"status": "rule_saved", "scope": scope, "key": name}
    key = string(req.get("asset"), "asset")
    assets = data["assets"]
    if op == "open":
        category = req.get("category")
        require(category in CATEGORIES, "Unknown category")
        brief = string(req.get("brief"), "brief")
        variants = req.get("variants")
        require(isinstance(variants, list) and variants, "Provide one named variant per requested output")
        variants = [string(v, "variant") for v in variants]
        refs = refs_for(key, req.get("refs", []))
        mode = req.get("identity_mode", "same" if category == "portrait" else "distinct")
        require(mode in {"same", "distinct"}, "identity_mode must be same or distinct")
        if key in assets:
            a = assets[key]
            require((category, brief, refs, variants, mode) ==
                    (a["category"], a["brief"], a["refs"], [s["variant"] for s in a["slots"]], a["identity_mode"]),
                    "Asset already exists with a different brief; edit it or assign a new asset key")
            return summary(data, key)
        assets[key] = {"category": category, "brief": brief, "refs": refs, "priority": None, "identity_mode": mode,
                       "slots": [new_slot(i, v) for i, v in enumerate(variants, 1)], "seen": {}}
        switch(data, key)
        return summary(data, key)
    require(key in assets, "Unknown asset")
    asset = assets[key]
    if op == "activate":
        switch(data, key)
        return summary(data, key)
    if op == "status":
        return summary(data, key)
    if key != data["active"]:
        return {"status": "stale", "reason": "inactive_asset"}
    if op == "compare":
        keys = req.get("with")
        require(isinstance(keys, list) and all(isinstance(k, str) and k in assets and k != key for k in keys),
                "Provide known other asset keys")
        asset["compare_with"] = list(dict.fromkeys(keys))
        return {"status": "review_comparison_set"}

    if op in {"edit", "invalidate"}:
        slot = get_slot(asset, req.get("slot"))
        current = slot["accepted"] or slot["base"]
        if op == "invalidate":
            if not current or string(req.get("seen"), "seen") != current["pixel_id"]:
                return {"status": "stale", "reason": "changed_image"}
            string(req.get("reason"), "reason")
            cancel_others(asset, slot)
            retire(asset, current)
            slot.update(base=None, accepted=None)
            revoke_dependencies(asset, current["ref"])
            notice(asset, "invalidated", slot["slot"], req["reason"])
            return rebuild(asset, slot, req.get("repair"))
        if "if_current" in req and (not current or current["pixel_id"] != req["if_current"]):
            return {"status": "stale", "reason": "changed_image"}
        change = string(req.get("change"), "change")
        cancel_others(asset, slot)
        if "refs" in req:
            previous = slot["refs"] if slot["refs"] is not None else asset["refs"]
            new = refs_for(key, req["refs"])
            if [r for r in previous if r["scope"] in {"identity", "full"}] != [r for r in new if r["scope"] in {"identity", "full"}]:
                current = None
            slot["refs"] = new
        if not slot["edits"] or slot["edits"][-1] != change:
            slot["edits"].append(change)
        slot.update(base=current, accepted=None, attempt=None, state="pending", failures=0)
        asset["priority"] = slot["slot"]
        return {"status": "edit", "slot": slot["slot"]}

    if op == "begin":
        for s in asset["slots"]:
            if s["state"] in {"generating", "review"}:
                a = s["attempt"]
                if s["state"] == "review":
                    return {"status": "review", "slot": s["slot"], "token": a["token"], **a["image"],
                            "input": clean_input(data, key, asset, s), "review_context": review_context(data, key, s)}
                return {"status": "in_flight", "slot": s["slot"], "token": a["token"]}
        remaining = [s for s in asset["slots"] if s["state"] != "accepted"]
        if not remaining:
            return {"status": "complete", "images": [s["accepted"] for s in asset["slots"]],
                    "notices": asset.get("notices", [])}
        slot = next((s for s in remaining if s["slot"] == asset["priority"]), remaining[0])
        if slot["state"] == "held":
            return {"status": "held", "slot": slot["slot"]}
        token = uuid.uuid4().hex
        prompt = clean_input(data, key, asset, slot)
        sources = [r["ref"] for r in prompt["refs"]]
        # Keep transitive sources when an edit uses the current base.
        if prompt["base"]:
            sources.extend(slot.get("sources", []))
        sources.extend(image["ref"] for image in [prompt["base"], prompt["series_identity"]] if image)
        slot.update(state="generating", attempt={"token": token, "image": None, "sources": list(dict.fromkeys(sources))})
        asset.setdefault("leases", {})[token] = slot["slot"]
        return {"status": "generate", "slot": slot["slot"], "token": token, "input": prompt}

    require(op in {"finish", "review", "absent"}, "Unknown operation")
    token = string(req.get("token"), "token")
    slot = next((s for s in asset["slots"] if s["attempt"] and s["attempt"]["token"] == token), None)
    if not slot:
        prior_slot = asset.get("leases", {}).get(token)
        if op == "finish" and prior_slot and req.get("pixel_id") not in asset["seen"]:
            notice(asset, "excluded", prior_slot, "迟到或多余的结果已排除")
        return {"status": "stale", "reason": "closed_token"}
    attempt = slot["attempt"]
    if op == "absent":
        require(req.get("confirmed") is True, "Reconcile the generator before retrying")
        require(slot["state"] == "generating", "A candidate already exists")
        if req.get("temporary") is True:
            slot.update(attempt=None, state="pending")
            asset["priority"] = slot["slot"]
            return {"status": "paused", "slot": slot["slot"]}
        return rebuild(asset, slot)
    if op == "finish":
        ref = string(req.get("ref"), "ref")
        pixel = string(req.get("pixel_id"), "pixel_id")
        image = {"ref": ref, "pixel_id": pixel}
        if attempt["image"]:
            if attempt["image"] != image:
                notice(asset, "excluded", slot["slot"], "同一版额外返回的结果已排除")
            return {"status": "duplicate" if attempt["image"] == image else "surplus",
                    "slot": slot["slot"]}
        if blocked(asset, ref, pixel) or pixel in asset["seen"] or any(
                item["ref"] == ref for item in asset["seen"].values()):
            # Another callback from this request can still deliver a fresh candidate.
            return {"status": "duplicate", "slot": slot["slot"], "awaiting": True}
        attempt["image"] = image
        asset["seen"][pixel] = {"ref": ref, "slot": slot["slot"]}
        slot["state"] = "review"
        return {"status": "review", "slot": slot["slot"], "token": token, **image,
                "input": clean_input(data, key, asset, slot), "review_context": review_context(data, key, slot)}

    require(slot["state"] == "review", "No candidate to review")
    image = attempt["image"]
    if string(req.get("seen"), "seen") != image["pixel_id"]:
        return {"status": "stale", "reason": "review_image_mismatch"}
    checks = evidence(req.get("checks"))
    passed = req.get("pass")
    require(type(passed) is bool and checks, "Provide a verdict with observed pixel evidence")
    if not passed:
        reason = string(req.get("reason"), "reason")
        retire(asset, image)
        notice(asset, "rejected", slot["slot"], reason)
        result = rebuild(asset, slot, req.get("repair"))
        return dict(result, reason=reason)
    require(set(checks) == set(CHECKS), "All six visual checks are required")
    require(not blocked(asset, image["ref"], image["pixel_id"]), "Candidate is quarantined")
    slot.update(state="accepted", attempt=None, accepted=image, base=image, failures=0, sources=attempt["sources"])
    asset["priority"] = None
    return {"status": "accepted", "slot": slot["slot"], **image,
            "complete": all(s["state"] == "accepted" for s in asset["slots"])}


def execute(path, request):
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=20)
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("CREATE TABLE IF NOT EXISTS ledger (id INTEGER PRIMARY KEY, data TEXT NOT NULL)")
        row = conn.execute("SELECT data FROM ledger WHERE id=1").fetchone()
        data = json.loads(row[0]) if row else {
            "active": None, "assets": {}, "banned_refs": [], "banned_pixels": []}
        response = dispatch(data, request)
        conn.execute("INSERT OR REPLACE INTO ledger VALUES(1, ?)", (json.dumps(data, ensure_ascii=False),))
        conn.commit()
        return response
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, required=True)
    args = parser.parse_args()
    try:
        req = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        require(isinstance(req, dict), "Expected one JSON request")
        result = execute(args.db, req)
    except (ValueError, OSError, sqlite3.Error) as exc:
        sys.stdout.buffer.write((json.dumps({"status": "error", "message": str(exc)}, ensure_ascii=False) + "\n").encode())
        return 1
    sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False) + "\n").encode())
    return 0


if __name__ == "__main__":
    sys.exit(main())
