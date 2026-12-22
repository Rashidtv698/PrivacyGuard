"""Run from the project root after installing requirements."""
import csv
import io
import sys
from pathlib import Path
from zipfile import ZipFile


def check_dataset(path):
    with ZipFile(path) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f"Corrupt entry: {bad}")
        groups = []
        for folder, suffix in [("sanitized_policies", ".html"), ("annotations", ".csv")]:
            ids = set()
            for name in archive.namelist():
                entry = Path(name)
                if entry.parent.name != folder or entry.suffix != suffix or entry.name.startswith("."):
                    continue
                content = archive.read(name).decode("utf-8-sig")
                if not content.strip():
                    raise ValueError(f"Empty file: {name}")
                if suffix == ".csv":
                    row = next(csv.reader(io.StringIO(content)))
                    if len(row) < 7:
                        raise ValueError(f"Unexpected annotation format: {name}")
                ids.add(entry.stem.split("_")[0])
            print(folder, len(ids), "policy IDs")
            groups.append(ids)
        if len(groups[0]) != 115 or groups[0] != groups[1]:
            raise ValueError("Expected 115 matching policy and annotation IDs")


if __name__ == "__main__":
    import sklearn
    import tensorflow as tf

    print(sys.version, "TensorFlow", tf.__version__, "scikit-learn", sklearn.__version__)
    layer = tf.keras.layers.Bidirectional(tf.keras.layers.LSTM(2))
    tf.debugging.assert_shapes([(layer(tf.ones((1, 3, 4))), (1, 4))])
    print("BiLSTM forward pass passed", flush=True)
    path = Path(__file__).resolve().parents[1] / "data/raw/OPP-115_v1_0.zip"
    if not path.is_file():
        sys.exit(f"Missing dataset: {path}. See README.md for download instructions.")
    check_dataset(path)
