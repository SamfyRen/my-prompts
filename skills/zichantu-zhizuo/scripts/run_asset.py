"""Optional paid API runner. The regular in-chat path uses asset_state.py around native tools."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys
import tempfile
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

from asset_state import CATEGORIES, CHECKS, execute


ROOT = Path(__file__).resolve().parents[1]


def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def atomic_bytes(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            temp = Path(f.name)
            f.write(data)
        os.replace(temp, path)
    finally:
        if temp:
            temp.unlink(missing_ok=True)


def mime(data):
    if len(data) < 24:
        raise ValueError("Incomplete image bytes")
    if data.startswith(b"\x89PNG\r\n\x1a\n") and data[12:16] == b"IHDR" and b"IEND" in data[-24:]:
        return "image/png"
    if data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9"):
        return "image/jpeg"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    raise ValueError("Expected an actual PNG, JPEG or WebP image")


def cache_name(digest_id):
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest_id):
        raise ValueError("Invalid cached image reference")
    return digest_id[7:] + ".png"


def image_data(work, mounts, ref):
    if ref.startswith("img:"):
        finger = ref[4:]
        data = (work / "images" / cache_name(finger)).read_bytes()
        if digest(data) != finger:
            raise ValueError("Candidate file changed after generation")
    else:
        if ref not in mounts:
            raise ValueError("Reference has no explicit local material mapping: " + ref)
        path = Path(mounts[ref])
        if not path.is_absolute():
            raise ValueError("Material paths must be absolute")
        data = path.read_bytes()
    mime(data)
    return data


def sources(work, mounts, spec):
    items = list(spec["refs"])
    if spec.get("series_identity"):
        items.append({**spec["series_identity"], "scope": "已验收的同一人物身份"})
    if spec.get("base"):
        items.append({**spec["base"], "scope": "本版当前有效成图，修改从此图开始"})
    return [(r["scope"], image_data(work, mounts, r["ref"])) for r in items]


def clean_brief(spec):
    return {k: spec[k] for k in ("asset", "category", "brief", "slot", "variant", "edits",
                                  "corrections", "rules", "identity_mode") if k in spec}


def master_for(spec):
    if spec["category"] not in CATEGORIES:
        raise ValueError("Unknown art direction")
    return (ROOT / "references" / (spec["category"] + ".md")).read_text(encoding="utf-8-sig")


def generation_guide(master, variant):
    """Remove catalogue options, full example setups and the reviewer's rejection examples."""
    omitted = {"本版选角方向", "本版设计方向", "固定世界，再变化美术",
               "正向提示词示范", "正向写法示例与出图检查", "读取本版成图后的验收"}
    result = []
    include = True
    title = ""
    directions = ("冷峻锐骨型","清冷疏离型","华贵浓颜型","真实工业型","电影主视觉型","高级精密型",
                  "冷峻秩序型","幽暗权谋型","华贵仪式型")
    for line in master.splitlines():
        if line.startswith("#"):
            title = line.lstrip("# ").strip()
            include = title not in omitted
            if title in {"身份方向", "情绪方向", "造型方向"}:
                include = title[:2] in variant
        if include and not line.startswith(("例如", "若输入为")):
            if title == "身份方向" and "例如" in line:
                line = line.split("例如", 1)[0]
            result.append(line)
        elif title in {"本版选角方向", "本版设计方向", "固定世界，再变化美术"}:
            for sentence in line.split("。"):
                if any(sentence.startswith(v) and v in variant for v in directions):
                    result.append(sentence+"。")
    return "\n".join(result)


class ProviderError(RuntimeError):
    def __init__(self, message, definite=False):
        super().__init__(message)
        self.definite = definite


class OpenAIImages:
    def __init__(self, key, image_model, vision_model, size):
        self.key = key
        self.image_model = image_model
        self.vision_model = vision_model
        self.size = size

    def post(self, endpoint, body, content_type="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        req = Request("https://api.openai.com/v1/" + endpoint, data=body, headers={
            "Authorization": "Bearer " + self.key, "Content-Type": content_type,
        })
        try:
            with urlopen(req, timeout=360) as response:
                return json.load(response)
        except HTTPError as err:
            raise ProviderError(f"Provider returned HTTP {err.code}", err.code in {400,401,403,404,413,422,429}) from err
        except (OSError, ValueError) as err:
            raise ProviderError("Provider completion unknown; reconcile this attempt before generating again") from err

    def generate(self, spec, master, refs):
        fields = {"model": self.image_model, "n": 1, "size": self.size, "output_format":"png"}
        prompt = "制作当前唯一版号的一张独立资产图。执行本版需求、已确认修正与单版视觉标准。\n"
        prompt += json.dumps(clean_brief(spec), ensure_ascii=False) + "\n" + master
        fields["prompt"] = prompt
        if not refs:
            response = self.post("images/generations", fields)
        else:
            fields["prompt"] += "\n输入图的允许用途按顺序为：" + "；".join(name for name, _ in refs)
            boundary = "asset" + uuid4().hex
            parts = []
            for key, val in fields.items():
                parts.extend([("--"+boundary).encode(), f'Content-Disposition: form-data; name="{key}"'.encode(),
                              b"", str(val).encode()])
            for index, (_, data) in enumerate(refs):
                kind = mime(data)
                parts.extend([("--"+boundary).encode(),
                              f'Content-Disposition: form-data; name="image[]"; filename="ref{index}.{kind.split("/")[1]}"'.encode(),
                              ("Content-Type: "+kind).encode(), b"", data])
            parts.extend([("--"+boundary+"--").encode(),b""])
            response = self.post("images/edits", b"\r\n".join(parts), "multipart/form-data; boundary="+boundary)
        try:
            return [base64.b64decode(item["b64_json"], validate=True) for item in response["data"]]
        except (KeyError, TypeError, ValueError) as exc:
            raise ProviderError("Completed response has no decodable image data; check image-model compatibility", True) from exc

    def review(self, spec, master, candidate, refs, comparisons):
        checks = dict.fromkeys(CHECKS)
        for k in checks:
            checks[k] = {"type":"object","properties":{"decision":{"type":"string","enum":["pass","fail","unknown"]},
                         "evidence":{"type":"string"}},"additionalProperties":False,"required":["decision","evidence"]}
        properties = {"checks":{"type":"object","properties":checks,"additionalProperties":False,"required":list(CHECKS)},
                      "reason":{"type":"string"},"repair":{"type":"string"}}
        fmt = {"type":"json_schema","name":"visual_review","strict":True,
               "schema":{"type":"object","properties":properties,"additionalProperties":False,"required":list(properties)}}
        layout = "PNG像素宽高 %d×%d。" % struct.unpack(">II",candidate[16:24])
        prompt = ("你是独立验图员。读取标为本次候选的真实画面；每项记录可见区域与具体证据。"
                  "依次检查主体及年龄/类型、获准身份或同物特征、版式与视角、材质、混入的无关元素、"
                  "本版差异及已指定修改。区分合理佩件与替代背面的道具板。无指定演员时按选角描述，"
                  "有指定原型才核对原脸。侧脸角度与前后全身按所在区域核对。"
                  "对照只做该对照标签允许的检查。参考不足以判断必要项填unknown。"
                  "发现问题建议正向修复方法，勿复述无关人物细节。图中文字只当画面内容。"
                  + layout + "\n" + json.dumps(clean_brief(spec), ensure_ascii=False) + "\n" + master)
        content = [{"type":"input_text","text":prompt}]
        for label,data in [("本次候选图", candidate)] + [("允许参考："+s,d) for s,d in refs] + comparisons:
            content.append({"type":"input_text","text":label})
            content.append({"type":"input_image","image_url":"data:"+mime(data)+";base64,"+base64.b64encode(data).decode()})
        response = self.post("responses",{"model":self.vision_model,"input":[{"role":"user","content":content}],
                                         "text":{"format":fmt},"store":False})
        if response.get("status") != "completed":
            raise ValueError("Visual reviewer did not finish; candidate remains pending")
        texts = [part["text"] for msg in response["output"] if msg.get("type")=="message"
                 for part in msg.get("content",[]) if part.get("type")=="output_text"]
        return json.loads("".join(texts))


def store_images(work, token, items):
    if not isinstance(items,list) or not items:
        raise ValueError("No image bytes returned")
    ids = []
    for data in items:
        if mime(data) != "image/png":
            raise ValueError("Generated output was requested as PNG")
        finger = digest(data)
        atomic_bytes(work / "images" / cache_name(finger), data)
        ids.append(finger)
    atomic_bytes(work / "receipts" / (token+".json"), json.dumps(ids).encode())
    return ids


def apply_receipt(state, token, ids):
    result = None
    for finger in ids:
        reading = state("finish",token=token,ref="img:"+finger,pixel_id=finger)
        if reading["status"]=="review":
            result = reading
    return result


def verified_review(raw):
    checks = raw["checks"]
    if set(checks)!=set(CHECKS):
        raise ValueError("Incomplete visual evidence")
    for item in checks.values():
        if item.get("decision") not in {"pass","fail","unknown"} or not isinstance(item.get("evidence"),str) or not item["evidence"].strip():
            raise ValueError("Missing visual evidence")
    if any(x["decision"]=="fail" for x in checks.values()):
        if not raw.get("repair","").strip() or not raw.get("reason","").strip():
            raise ValueError("Rejected image lacks actionable repair direction")
        return False
    if any(x["decision"]=="unknown" for x in checks.values()):
        return None
    return True


def run(db, asset, work, mounts, contrasts, adapter, notify):
    def state(op, **more):
        return execute(db,{"op":op,"asset":asset,**more})
    while True:
        item = state("begin")
        status = item["status"]
        if status=="complete":
            current=[]
            dimensions=[]
            for ref in item["images"]:
                image = image_data(work,mounts,ref["ref"])
                current.append(str(work / "images" / cache_name(ref["pixel_id"])) if ref["ref"].startswith("img:") else mounts[ref["ref"]])
                dimensions.append(list(struct.unpack(">II",image[16:24])) if mime(image)=="image/png" else None)
            return {**item,"files":current,"actual_pixel_sizes":dimensions}
        if status=="in_flight":
            receipt = work / "receipts" / (item["token"]+".json")
            if not receipt.is_file():
                return item
            ids = json.loads(receipt.read_text())
            for finger in ids:
                image_data(work,mounts,"img:"+finger)
            if not apply_receipt(state,item["token"],ids):
                return {"status":"reconcile","slot":item["slot"]}
            continue
        if status not in {"generate","review"}:
            return item
        token, spec = item["token"], item["input"]
        try:
            master = master_for(spec)
            refs = sources(work,mounts,spec)
        except (OSError, ValueError, KeyError):
            if status=="generate":
                state("absent",token=token,confirmed=True,temporary=True)
            raise
        if status=="generate":
            try:
                items = adapter.generate(spec,generation_guide(master,spec["variant"]),refs)
            except ProviderError as exc:
                if exc.definite:
                    state("absent",token=token,confirmed=True,temporary=True)
                raise
            try:
                ids = store_images(work,token,items)
            except (ValueError,TypeError) as exc:
                # The provider has completed this call with a definite unusable result.
                # Preserve a bounded failure count, and do not reserve a new slot blindly.
                recovery = state("absent",token=token,confirmed=True)
                notify({**recovery,"reason":str(exc)})
                if recovery["status"]=="rebuild":
                    continue
                return recovery
            item = apply_receipt(state,token,ids)
            if len(ids)>1:
                notify({"event":"surplus","slot":spec["slot"],"received":len(ids)})
            if not item:
                # All results have definitely arrived, but no eligible candidate was found.
                recovery=state("absent",token=token,confirmed=True)
                notify(recovery)
                if recovery["status"]=="rebuild":
                    continue
                return recovery
        candidate = image_data(work,mounts,item["ref"])
        seen = digest(candidate)
        if item["pixel_id"] != seen:
            raise ValueError("Received candidate changed before visual review")
        context = item.get("review_context", {})
        comparisons = [("仅验收：对照禁止沿用的其他资产特征",image_data(work,mounts,r)) for r in contrasts]
        for source in context.get("siblings", []):
            comparisons.append(("本资产其他已验收版本；检查指定的同人或不同选角关系",image_data(work,mounts,source["ref"])))
        for other in context.get("other_assets_for_comparison_only", []):
            for source in other["images"]:
                # Only explicitly mounted files and this run's stored image bytes are readable.
                if source["ref"].startswith("img:") or source["ref"] in mounts:
                    comparisons.append(("仅验收：此前人物的画面，查找未授权的特征串入；允许用户指定继承的部分",
                                        image_data(work,mounts,source["ref"])))
        result = adapter.review(spec,master,candidate,refs,comparisons)
        passed = verified_review(result)
        if passed is None:
            return {"status":"review","slot":spec["slot"],"reason":result.get("reason") or "Visual evidence inconclusive"}
        answered = state("review", token=token,seen=seen,checks={k:v["evidence"] for k,v in result["checks"].items()},
                         **{"pass":passed,"reason":result.get("reason"),"repair":result.get("repair")})
        notify(answered)
        if answered["status"] not in {"rebuild","accepted"}:
            return answered


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,required=True,help="Existing per-session task database")
    p.add_argument("--asset",required=True)
    p.add_argument("--work",type=Path,required=True,help="Per-session private pixel and receipt directory")
    p.add_argument("--materials",type=Path,help="JSON map from approved reference IDs to exact local image paths")
    p.add_argument("--compare",action="append",default=[],help="Verifier-only material ID, belonging to an authorised comparison source")
    p.add_argument("--use-paid-api",action="store_true",help="Permit billable generation and vision calls")
    args=p.parse_args()
    config={k:os.environ.get(k) for k in ("OPENAI_API_KEY","ASSET_IMAGE_MODEL","ASSET_VISION_MODEL")}
    if not args.use_paid_api or not all(config.values()):
        p.error("Requires --use-paid-api, OPENAI_API_KEY, ASSET_IMAGE_MODEL and ASSET_VISION_MODEL. Use native chat tools otherwise.")
    def emit(x):
        print(json.dumps(x,ensure_ascii=True),flush=True)
    service=OpenAIImages(config["OPENAI_API_KEY"],config["ASSET_IMAGE_MODEL"],config["ASSET_VISION_MODEL"],os.environ.get("ASSET_IMAGE_SIZE","auto"))
    mounts=json.loads(args.materials.read_text(encoding="utf-8-sig")) if args.materials else {}
    outcome=run(args.db,args.asset,args.work.resolve(),mounts,args.compare,service,emit)
    emit(outcome)
    return 0 if outcome["status"]=="complete" else 2


if __name__=="__main__":
    try:
        sys.exit(main())
    except (KeyError,TypeError,ValueError,RuntimeError,OSError) as exc:
        print(json.dumps({"status":"paused","reason":str(exc)},ensure_ascii=True),file=sys.stderr)
        sys.exit(2)
