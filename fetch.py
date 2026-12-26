"""Download the pinned PyPI source distributions, verifying their digests."""

from pathlib import Path
import concurrent.futures, hashlib, json, tarfile, urllib.request, sys, shutil

root = Path(__file__).resolve().parent
versions = dict(
    jinja2="3.1.6",
    click="8.1.8",
    sqlparse="0.5.3",
    pyparsing="3.2.3",
    networkx="3.4.2",
    markdown="3.7",
)


def fetch(name):
    cache = root / "corpus"
    cache.mkdir(exist_ok=True)
    v = versions[name]
    data = json.load(
        urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{v}/json", timeout=40)
    )
    item = next(x for x in data["urls"] if x["packagetype"] == "sdist")
    dest = cache / item["filename"]
    if not dest.exists():
        dest.write_bytes(urllib.request.urlopen(item["url"], timeout=120).read())
    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    assert digest == item["digests"]["sha256"]
    print(name, v, digest, flush=True)
    base = cache / name
    with tarfile.open(dest) as tar:
        for obj in tar:
            if not obj.isfile():
                continue
            path = base.joinpath(*Path(obj.name).parts[1:])
            if not path.resolve().is_relative_to(base.resolve()):
                raise ValueError(obj.name)
            path.parent.mkdir(exist_ok=True, parents=True)
            with path.open("wb") as fh:
                shutil.copyfileobj(tar.extractfile(obj), fh)


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        list(pool.map(fetch, sys.argv[1:] or versions))
