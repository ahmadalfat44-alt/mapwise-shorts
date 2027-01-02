"""Real-ESRGAN general x4v3 (BSD-3-Clause) di CPU lewat ONNX Runtime, tanpa PyTorch.

Yang dipakai varian "wdn": pada foto uji PBM hasilnya paling dekat dengan foto asli dibanding varian lain.
Bobot diunduh sekali dari rilis resmi, dicek sha256, dan dibaca dengan pickle yang dibatasi (tidak menjalankan kode).
"""
import hashlib
import pickle
import urllib.request
import zipfile
from collections import OrderedDict
from pathlib import Path

import numpy as np
from PIL import Image

URL = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-wdn-x4v3.pth"
SHA256 = "1641f8c4464b9f097c9fdda5589273713f67cf59f3d909e0bd688f0cee269dca"
SCALE = 4
_DTYPE = {"FloatStorage": np.float32, "HalfStorage": np.float16, "LongStorage": np.int64}


def weights_file(folder: Path) -> Path:
    p = Path(folder) / URL.rsplit("/", 1)[1]
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".part")
        with urllib.request.urlopen(URL, timeout=60) as r:
            tmp.write_bytes(r.read())
        tmp.replace(p)
    got = hashlib.sha256(p.read_bytes()).hexdigest()
    if got != SHA256:
        p.unlink()
        raise RuntimeError(f"sha256 model tidak cocok: {got}")
    return p


def read_weights(path: Path) -> dict:
    z = zipfile.ZipFile(path)
    root = next(n for n in z.namelist() if n.endswith("data.pkl"))[: -len("data.pkl")]

    def tensor(store, offset, size, stride, *_):
        return np.lib.stride_tricks.as_strided(store[offset:], size, [s * store.itemsize for s in stride]).astype(np.float32)

    class Reader(pickle.Unpickler):
        def find_class(self, module, name):
            if (module, name) == ("collections", "OrderedDict"):
                return OrderedDict
            if module == "torch" and name in _DTYPE:
                return name
            if (module, name) == ("torch._utils", "_rebuild_tensor_v2"):
                return tensor
            raise pickle.UnpicklingError(f"tidak diizinkan: {module}.{name}")

        def persistent_load(self, pid):
            return np.frombuffer(z.read(f"{root}data/{pid[2]}"), _DTYPE[pid[1]])

    d = Reader(z.open(root + "data.pkl")).load()
    return d.get("params_ema", d.get("params", d))


def build_onnx(w: dict) -> bytes:
    """Susun jaringan SRVGG: deret conv + PReLU, pixel shuffle x4, ditambah gambar asli yang diperbesar."""
    from onnx import TensorProto, helper, numpy_helper
    nodes, inits = [], []

    def const(v):
        inits.append(numpy_helper.from_array(np.asarray(v), f"c{len(inits)}"))
        return f"c{len(inits) - 1}"

    def op(kind, *inputs, **attrs):
        nodes.append(helper.make_node(kind, list(inputs), [f"t{len(nodes)}"], **attrs))
        return f"t{len(nodes) - 1}"

    x = "x"
    for i in range(max(int(k.split(".")[1]) for k in w) + 1):
        k = f"body.{i}"
        if f"{k}.bias" in w:
            x = op("Conv", x, const(w[f"{k}.weight"]), const(w[f"{k}.bias"]), pads=[1, 1, 1, 1])
        elif f"{k}.weight" in w:
            x = op("PRelu", x, const(w[f"{k}.weight"].reshape(-1, 1, 1)))
    x = op("DepthToSpace", x, blocksize=SCALE, mode="CRD")
    base = op("Resize", "x", "", const(np.array([1, 1, SCALE, SCALE], np.float32)), mode="nearest",
              coordinate_transformation_mode="asymmetric", nearest_mode="floor")
    y = op("Add", x, base)
    g = helper.make_graph(nodes, "srvgg", [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 3, None, None])],
                          [helper.make_tensor_value_info(y, TensorProto.FLOAT, None)], inits)
    m = helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)])
    m.ir_version = 9
    return m.SerializeToString()


def tiled(im: np.ndarray, net, tile=256, pad=40) -> np.ndarray:
    """Jalankan `net` per ubin dengan tepi tumpang tindih. pad > 34 (jangkauan 34 conv 3x3), jadi tanpa garis sambungan."""
    h, w = im.shape[:2]
    p = np.pad(im, ((pad, pad), (pad, pad), (0, 0)), mode="symmetric")
    out = np.zeros((h * SCALE, w * SCALE, 3), np.uint8)
    e = pad * SCALE
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            t = p[y:min(y + tile, h) + 2 * pad, x:min(x + tile, w) + 2 * pad]
            o = net((t.transpose(2, 0, 1)[None] / 255).astype(np.float32))[0].transpose(1, 2, 0)[e:-e, e:-e]
            out[y * SCALE:y * SCALE + o.shape[0], x * SCALE:x * SCALE + o.shape[1]] = (o.clip(0, 1) * 255 + .5).astype(np.uint8)
    return out


class Upscaler:
    def __init__(self, folder: Path):
        import onnxruntime as ort
        self.s = ort.InferenceSession(build_onnx(read_weights(weights_file(folder))), providers=["CPUExecutionProvider"])

    def __call__(self, im: Image.Image) -> Image.Image:
        a = np.asarray(im.convert("RGB"))
        out = Image.fromarray(tiled(a, lambda t: self.s.run(None, {"x": t})[0]))
        if np.abs(a.astype(np.int16) - a[..., :1]).max() < 4:      # foto hitam putih tidak boleh mendapat warna
            out = out.convert("L").convert("RGB")
        return out
