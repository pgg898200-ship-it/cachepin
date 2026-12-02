"""Install a release wheel offline and check its public commands from an empty directory."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import venv

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        environment = work / "env"
        venv.EnvBuilder(with_pip=True).create(environment)
        scripts = environment / ("Scripts" if sys.platform == "win32" else "bin")
        subprocess.run([scripts / "python", "-m", "pip", "install", "--no-index", "--no-deps",
                        args.wheel.resolve()], cwd=work, check=True)

        def run(name, *arguments, data=None):
            return subprocess.check_output([scripts / name, *arguments], input=data, text=True, cwd=work)

        demo = json.loads(run("racecurve-demo"))
        assert (demo["delay_us"], demo["holdout"]["slo_misses"], demo["holdout"]["backup_launches"]) == (1177, 0, 42)
        observations = run("racecurve-otlp", ROOT / "integrations/race.otlp.jsonl")
        bounds = json.loads(run("racecurve-bounds", "-", "--slo-us", "10", "--delay-us", "15", data=observations))
        assert bounds["queries"][0]["backup_launches"] == [0, 1]
        if args.wheel.name.startswith("racecurve_tools-0.4.0-"):
            options = ["--earlier-us", "5", "--later-us", "15", "--slo-us", "10"]
            path = work / "observations.csv"
            path.write_text(observations)
            paired = run("racecurve-compare", "-", *options, data=observations)
            assert paired == run("racecurve-compare", path, *options)
            assert json.loads(paired) == dict(requests=1, earlier_us=5, later_us=15, slo_us=10,
                                              extra_launches=[0, 1], misses_prevented=[0, 1],
                                              sum_response_saved_us=[0, 10])
        vector = ROOT / "integrations/moss-prometheus.json"
        options = ["--deadline-s", "60", "--delay-s", "10"]
        histogram = run("racecurve-prometheus", vector, *options)
        assert histogram == run("racecurve-prometheus", "-", *options, data=vector.read_text())
        assert json.loads(histogram) == [dict(delay_s="10", requests=36, backup_launches=[11, 11], slo_misses=[0, 6])]

        parent = dict(traceID="t", spanID="p", operationName="join", startTime=0, duration=20, references=[])
        child = dict(parent, spanID="c", operationName="child", startTime=13, duration=6,
                     references=[dict(traceID="t", spanID="p", refType="CHILD_OF")])
        path = work / "trace.json"
        path.write_text(json.dumps(dict(traceID="t", spans=[parent, child])))
        options = ["--parent-operation", "join", "--deadline-us", "16", "--delay-us", "4"]
        fanout = run("racecurve-jaeger", path, *options)
        assert fanout == run("racecurve-jaeger", "-", *options, data=path.read_text())
        assert json.loads(fanout)["queries"][0]["sum_join_us"] == [17, 19]
        if not args.wheel.name.startswith("racecurve_tools-0.3.0-"):
            root = dict(traceId="a" * 32, spanId="1" * 16, name="join",
                        startTimeUnixNano="1000000000000000000", endTimeUnixNano="1000000000000000999")
            leaf = dict(root, spanId="2" * 16, name="leaf", parentSpanId=root["spanId"],
                        startTimeUnixNano="1000000000000000101", endTimeUnixNano="1000000000000000302")
            raw = {"resourceSpans": [{"scopeSpans": [{"spans": [root, leaf]}]}]}
            path.write_text(json.dumps({"result": raw}))
            options = ["--parent-operation", "join", "--deadline-ns", "301", "--delay-ns", "200", "201"]
            fanout = run("racecurve-jaeger-v3", path, *options)
            assert fanout == run("racecurve-jaeger-v3", "-", *options, data=json.dumps(raw))
            assert json.loads(fanout)["queries"] == [
                dict(delay_ns=200, backup_launches=1, join_misses=[0, 1], sum_join_ns=[301, 302]),
                dict(delay_ns=201, backup_launches=0, join_misses=[1, 1], sum_join_ns=[302, 302])]
    print("Installed commands reproduced their expected results.")


if __name__ == "__main__":
    main()
