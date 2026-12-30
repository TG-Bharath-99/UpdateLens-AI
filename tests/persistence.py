"""Exercise a separate synthetic artifact across two Python processes."""
import json
import sys
from pathlib import Path
from test_lens import analyze, synthetic_rows


def main(action, directory):
    marker = directory / "expected.json"
    rows = synthetic_rows()
    if action == "create":
        directory.mkdir(exist_ok=False)
        result = analyze(rows, [], directory, train=True)
        marker.write_text(json.dumps([result["score"], result["held"]]))
    elif action == "check":
        result = analyze(rows, [], directory)
        if [result["score"], result["held"]] != json.loads(marker.read_text()):
            raise RuntimeError("Model reload changed the held-out count or score")
        (directory / "forest.joblib").unlink()
        marker.unlink()
        directory.rmdir()
    else:
        raise ValueError(action)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
