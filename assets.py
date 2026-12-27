"""Pinned, public GPT-1900 data files. No remote Python modules are executed."""
import argparse
import hashlib
import pickle
from pathlib import Path
from urllib.request import urlopen

MODELS = {
    "base": {
        "repo": "mhla/gpt1900-d34-22btok",
        "revision": "d6330f9f0a17ce13da36fb951d7987bb03e6fbd0",
        "step": 10507,
        "sha256": "0aff5326add2d9ba0a898555cc03dc199565ef2fa26e60fe1d9548abf2e91902",
    },
    "v11": {
        "repo": "mhla/gpt1900-d34-contradiction-rl-v11",
        "revision": "71bf395f06dff39ad5ee9f8981b941b3c37daae9",
        "step": 839,
        "sha256": "ffcca95da86e4a60a07bf65a137473b5c74ff3e7944188cafa01abb21485d726",
    },
}
TOKENIZER_SHA = "5e7d5a9088a7eb1743132eaebf8c7d448f88dc62ba0be2dec3d5e2489ede648b"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify(path, expected):
    if digest(path) != expected:
        raise ValueError(f"SHA-256 mismatch for {path}")


class EncodingReader(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) == ("tiktoken.core", "Encoding"):
            from tiktoken.core import Encoding
            return Encoding
        raise pickle.UnpicklingError(f"Unexpected class {module}.{name}")


def tokenizer(folder):
    path = folder / "tokenizer.pkl"
    verify(path, TOKENIZER_SHA)
    with path.open("rb") as f:
        return EncodingReader(f).load()


def download(path, url, sha):
    if path.exists():
        verify(path, sha)
        return
    # Range requests also work on proxies that limit the size of each response.
    temp = path.with_suffix(".part")
    size = None
    with temp.open("ab") as out:
        from urllib.request import Request
        while size is None or out.tell() < size:
            start = out.tell()
            end = start + 48 * 1024**2 - 1
            req = Request(url, headers={"Range": f"bytes={start}-{end}"})
            with urlopen(req, timeout=180) as reply:
                if reply.status == 206:
                    span = reply.headers["Content-Range"]
                    if not span.startswith(f"bytes {start}-"):
                        raise ValueError(span)
                    size = int(span.split("/")[-1])
                elif start or reply.status != 200:
                    raise ValueError("Server refused range request")
                while block := reply.read(1024**2):
                    out.write(block)
                if size is None or out.tell() == start:
                    break
    verify(temp, sha)
    temp.replace(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--weights", type=Path, default=Path("weights"))
    args = parser.parse_args()
    args.weights.mkdir(parents=True, exist_ok=True)
    spec = MODELS[args.model]
    root = "https://huggingface.co/{repo}/resolve/{revision}".format(**spec)
    download(args.weights / "tokenizer.pkl", root + "/tokenizer/tokenizer.pkl", TOKENIZER_SHA)
    download(args.weights / (args.model + ".pt"),
             root + "/model_{step:06d}.pt".format(**spec), spec["sha256"])
