"""Run the actual Alloy 6.2 Analyzer and retain reproducible textual evidence.

Usage: python3 lab08_verify.py /absolute/path/to/org.alloytools.alloy.dist.jar
Java 17+ and the official Alloy JAR are the only external dependencies.
No screenshots are generated. Expected counterexamples count as expected results.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile

import shutil
ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "build" / "alloy"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snake(name):
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def make_mutant():
    source = (HERE / "lab08_model_dynamic.als").read_text(encoding="utf-8")
    declarations = source.split("// COMMANDS\n", 1)[0]
    target = "  n.phase in PrepPhase // MUTATION_TARGET: pause is preparation-only.\n"
    if declarations.count(target) != 1:
        raise ValueError("Exactly one marked Pause guard must be present")
    declarations = declarations.replace(
        target, "  // MUTATED: the preparation-only Pause guard was removed.\n")
    declarations = declarations.replace(
        "module lab08_model_dynamic", "module lab08_model_mutant", 1)
    mutant = HERE / "lab08_model_mutant.als"
    mutant.write_text(declarations +
        "// Only this assertion is executed in the mutation experiment.\n"
        "check Safety for 2 but 4 Int, 8 steps expect 1\n", encoding="utf-8")
    return mutant


def read_xml(path):
    result = []
    root = ET.parse(path).getroot()
    for inst in root.findall("instance"):
        sigs = {
            s.get("label").split("/")[-1]: [a.get("label") for a in s.findall("atom")]
            for s in inst.findall("sig") if s.get("builtin") != "yes"
        }
        # Alloy can overload the same field name on disjoint owner types.
        fields = {}
        for field in inst.findall("field"):
            fields.setdefault(field.get("label"), []).extend(
                [[a.get("label") for a in t.findall("atom")]
                 for t in field.findall("tuple")])
        result.append({"sigs": sigs, "fields": fields})
    meta = root.find("instance").attrib
    return {"length": int(meta["tracelength"]),
            "loop_start": int(meta["tracelength"]) - int(meta["looplength"]),
            "states": result}


def scalar(fields, name, atom):
    value = next((row[1] for row in fields.get(name, []) if row[0] == atom), "—")
    if name in {"reader", "copy", "notice", "card", "edition"}:
        return value
    return value.removesuffix("$0")


def trace_markdown(label, trace):
    lines = [f"## {label}", "",
             f"Станів: **{trace['length']}**. Після останнього стану траса "
             f"повертається до стану **{trace['loop_start']}**.", "",
             "| Стан | Сповіщення | Фаза | Спроби | Строк повтору | Історія | Шлюз |",
             "|---|---|---|---|---|---|---|"]
    for i, state in enumerate(trace["states"]):
        fields = state["fields"]
        atoms = state["sigs"].get("Notification", [])
        for n in atoms or ["—"]:
            values = [str(i), n] + [scalar(fields, key, n)
                for key in ("phase", "attempts", "retryAt", "resumeTo")]
            gateway = fields.get("gatewayUp", [])
            values.append(gateway[0][1].removesuffix("$0") if gateway else "—")
            lines.append("| " + " | ".join(values) + " |")
    lines += ["", "Зв'язки бронювань у кінцевому стані: `" +
              json.dumps(trace["states"][-1]["fields"].get("noticeOf", []),
                         ensure_ascii=False) + "`.", ""]
    return "\n".join(lines)


def static_review(label, trace):
    state = trace["states"][0]
    sigs, fields = state["sigs"], state["fields"]
    lines = [f"### {label}", "",
             "| Бронювання | Читач | Примірник | Стан резерву | Сповіщення | Статус сповіщення |",
             "|---|---|---|---|---|---|"]
    for r in sigs.get("Reservation", []):
        notice = next((row[1] for row in fields.get("notice", []) if row[0] == r), "—")
        cells = [r, scalar(fields, "reader", r), scalar(fields, "copy", r),
                 scalar(fields, "state", r), notice,
                 scalar(fields, "state", notice)]
        lines.append("| " + " | ".join(cells) + " |")
    for name in ("card", "editions", "edition", "state"):
        lines += ["", f"`{name}` = `" + json.dumps(fields.get(name, []), ensure_ascii=False) + "`."]
    lines += [""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jar", type=Path)
    parser.add_argument("--solver", default="glucose")
    parser.add_argument("--timeout", type=int, default=900,
                        help="Timeout in seconds for each complete model")
    args = parser.parse_args()
    jar = args.jar.resolve(strict=True)
    HERE.mkdir(parents=True,exist_ok=True)
    for name in ("static", "static_fixed", "dynamic", "mutant"):
        shutil.copyfile(ROOT/"models"/f"lab08_{name}.als",HERE/f"lab08_model_{name}.als")
    evidence = HERE / "lab08_evidence"
    evidence.mkdir(exist_ok=True)
    mutant = make_mutant()
    if mutant.read_bytes() != (ROOT/"models/lab08_mutant.als").read_bytes():
        raise ValueError("Mutant differs from the supplied model")
    jobs = [("static", HERE / "lab08_model_static.als", 3),
            ("static_fixed", HERE / "lab08_model_static_fixed.als", 1),
            ("dynamic", HERE / "lab08_model_dynamic.als", 1),
            ("mutant", mutant, 1)]
    java = subprocess.run(["java", "-version"], capture_output=True, text=True, check=True)
    with zipfile.ZipFile(jar) as bundle:
        manifest = bundle.read("META-INF/MANIFEST.MF").decode("utf-8")
    rows, traces, models = [], {}, {}
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="lab08_analysis_", dir=HERE.parent) as temp:
        temp = Path(temp)
        native_tmp = temp / "java_tmp"
        native_tmp.mkdir()
        env = dict(os.environ, TMPDIR=str(native_tmp))
        for part, model, repeat in jobs:
            out = temp / part
            command = ["java", "-Xmx1536m", f"-Djava.io.tmpdir={native_tmp}",
                       "-Djava.awt.headless=true", "-jar", str(jar), "exec",
                       "-s", args.solver, "-n", "-t", "xml", "-r", str(repeat),
                       "-c", "*", "-o", str(out), str(model)]
            print(f"Analyzing {model.name} ...", flush=True)
            began = time.monotonic()
            try:
                proc = subprocess.run(command, env=env, capture_output=True,
                                      text=True, timeout=args.timeout)
            except subprocess.TimeoutExpired as exc:
                partial = (exc.stdout or b"") + (exc.stderr or b"")
                if isinstance(partial, bytes):
                    partial = partial.decode("utf-8", errors="replace")
                (evidence / f"lab08_{part}.log").write_text(partial, encoding="utf-8")
                raise SystemExit(f"Analyzer timed out for {model.name}; no success is claimed")
            log = proc.stdout + "\n" + proc.stderr
            # Preserve the tool's output while removing terminal cursor backspaces.
            log = log.replace("\b", "")
            (evidence / f"lab08_{part}.log").write_text(log, encoding="utf-8")
            if proc.returncode:
                raise SystemExit(f"Analyzer exited {proc.returncode}:\n{log}")
            receipt = json.loads((out / "receipt.json").read_text(encoding="utf-8"))
            (evidence / f"lab08_{part}_receipt.json").write_text(
                json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            if receipt.get("noOverflow") is not True:
                raise ValueError("Overflow protection must be enabled")
            models[part] = {"source": model.name, "sha256": sha256(model),
                            "seconds": round(time.monotonic() - began, 3),
                            "solver": receipt["solver"], "commands": len(receipt["commands"])}
            for label, item in receipt["commands"].items():
                solutions = item.get("solution", [])
                expected_sat = item.get("expects", 0) == 1
                actual_sat = bool(solutions)
                xmls = sorted(out.glob(label + "-solution-*.xml"))
                if len(xmls) != len(solutions):
                    raise ValueError(f"XML/receipt solution count mismatch: {part}/{label}")
                names = []
                for idx, xml in enumerate(xmls):
                    dest = evidence / f"lab08_{part}_{snake(label)}_{idx:02d}.xml"
                    dest.write_bytes(xml.read_bytes())
                    names.append(dest.name)
                    traces[f"{part}/{label}/{idx}"] = read_xml(dest)
                rows.append({"model": part, "name": label, "kind": item["type"],
                             "scope": item["overall"], "bitwidth": item["bitwidth"],
                             "max_steps": item["maxprefix"], "command": item["source"],
                             "expected_sat": expected_sat, "sat": actual_sat,
                             "solutions": len(solutions), "xml": names,
                             "ok": expected_sat == actual_sat})
                if part == "static" and label in ("ReservationWithNotification", "HistoryOfSameCopy"):
                    if len(solutions) < 3:
                        raise ValueError("Three instances per static scenario must be enumerated")
            print(f"  {len(receipt['commands'])} commands, {models[part]['seconds']} s", flush=True)
    summary = {"alloy_jar_sha256": sha256(jar), "solver": args.solver,
               "alloy_manifest_version": re.findall(r"(?:Bundle-Version|Implementation-Version): (.+)", manifest),
               "java": (java.stderr or java.stdout).strip(), "models": models,
               "seconds": round(time.monotonic() - started, 3), "results": rows}
    (HERE / "lab08_results.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (HERE / "lab08_trace_data.json").write_text(
        json.dumps(traces, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = ["# Результати фактичного запуску Alloy Analyzer", "",
          "`SAT` для `run` означає знайдений екземпляр; для `check` — знайдений контрприклад. "
          "`UNSAT` для `check` означає відсутність контрприкладу лише в зазначених межах.", "",
          "| № | Модель | Команда | Межа | Int | Кроки | Результат | expect | Збіг |",
          "|---|---|---|---|---|---|---|---|---|"]
    for i, row in enumerate(rows, 1):
        cmd = f"{row['kind']} {row['name']}"
        md.append(f"| {i} | {row['model']} | `{cmd}` | {row['scope']} | {row['bitwidth']} | "
                  f"{row['max_steps'] if row['max_steps'] > 0 else '—'} | "
                  f"{'SAT' if row['sat'] else 'UNSAT'} | {int(row['expected_sat'])} | "
                  f"{'так' if row['ok'] else 'НІ'} |")
    md += ["", "Точні області команд (зокрема `exactly`):", ""]
    for row in rows:
        md.append(f"- `{row['command']}`; `expect {int(row['expected_sat'])}`.")
    md += ["", f"Збіг очікувань: **{sum(r['ok'] for r in rows)}/{len(rows)}**.", ""]
    (HERE / "lab08_results.md").write_text("\n".join(md), encoding="utf-8")
    selected = [("dynamic/DeliveryWithoutAssumptions/0", "Живучість без припущень"),
                ("dynamic/DeliveryWithWorkers/0", "Живучість лише зі справедливістю воркера"),
                ("dynamic/FullScenario/0", "Повний сценарій із паузою й повтором"),
                ("dynamic/FairSuccessfulRun/0", "Здійсненність припущень"),
                ("mutant/Safety/0", "Мутація: вилучена передумова Pause")]
    text = ["# Траси, прочитані з XML Alloy Analyzer", "",
            "Назви атомів на кшталт `Notification$0` походять із аналізатора. "
            "Номер початку циклу взято з `tracelength - looplength`.", ""]
    for key, title in selected:
        if key in traces:
            text.append(trace_markdown(title, traces[key]))
    text += ["## Статичні екземпляри й контрприклад", ""]
    for label in ("ReservationWithNotification", "HistoryOfSameCopy", "NoDoubleActiveReservation"):
        count = 3 if label != "NoDoubleActiveReservation" else 1
        for i in range(count):
            key = f"static/{label}/{i}"
            if key in traces:
                text.append(static_review(f"{label}, екземпляр {i + 1}", traces[key]))
    (HERE / "lab08_traces.md").write_text("\n".join(text), encoding="utf-8")
    failed = [f"{r['model']}/{r['name']}" for r in rows if not r["ok"]]
    print(f"Expected outcomes matched: {len(rows) - len(failed)}/{len(rows)}", flush=True)
    if failed:
        raise SystemExit("Unexpected outcomes: " + ", ".join(failed))


if __name__ == "__main__":
    main()
