#!/usr/bin/env python3
"""Run the ALPHA UNLOCKED roadmap from an isolated, locally versioned checkout."""
import argparse
import fcntl
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from preflight import digest

ROOT = Path(__file__).resolve().parents[1]
REF = "refs/heads/alpha-dev/validated"
RECORD = "camera_dev/checkpoints/latest.json"
INTERVAL = 30
MAX_ATTEMPTS = 3
STOPPING = False


@dataclass(frozen=True)
class Stage:
    name: str
    goal: str
    implement: bool = False
    evidence: tuple[str, ...] = ()


ROADMAP = (
    Stage("9-apk", "Verify the APK, offline build reproducibility and all host regressions."),
    Stage("9-raw", "Compare untouched ILCE-7M2 4.01 compressed and uncompressed ARWs to LibRaw."),
    Stage("10-api", "Implement target-only, read-only capability diagnostics for supported Sony interfaces, using existing stubs and app APIs. Separate declared interfaces from observed behavior.", True),
    Stage("10-camera", "Verify the supported interfaces and document unsupported calls on the target camera.",
          evidence=("launch_exit", "native_api_availability", "preview_timebase_geometry", "capture_restore")),
    Stage("11-sharpness", "Implement on-camera sharpness measurement and motion-blur prevention. Use only measured and validated preview timing/geometry and existing safe camera controls. Test measurement repeatability, motion and invalid inputs.", True),
    Stage("11-camera", "Verify sharpness repeatability and motion-blur performance on the target camera.",
          evidence=("sharpness_repeatability", "paired_motion_blur_trials", "capture_restore")),
    Stage("12-autofocus", "Improve autofocus accuracy, subject tracking and eye-target assistance using verified capabilities. Cover track loss, stale callbacks and fallback behavior with regression tests.", True),
    Stage("12-camera", "Verify autofocus, tracking and eye-target performance on the target camera.",
          evidence=("paired_autofocus_trials", "subject_tracking", "eye_target_assistance", "capture_restore")),
)

HOST_IMPLEMENTATIONS = {
    "10-camera": "10-api",
    "11-camera": "11-sharpness",
    "12-camera": "12-autofocus",
}


class Interrupted(Exception):
    pass


class Blocked(Exception):
    pass


class CommandFailed(RuntimeError):
    def __init__(self, log, returncode):
        super().__init__(f"{log.name} exited {returncode}")
        self.returncode = returncode


def stop(_signal, _frame):
    global STOPPING
    STOPPING = True


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def pause(seconds):
    end = time.monotonic() + seconds
    while not STOPPING and (remaining := end - time.monotonic()) > 0:
        time.sleep(min(remaining, 0.25))


def write_json(path, record):
    data = json.dumps(record, indent=2, allow_nan=False) + "\n"
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
        temporary = Path(stream.name)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def git(*args, cwd=None, check=True, input=None):
    return subprocess.run(
        ["git", "-c", "core.hooksPath=/dev/null", *args], cwd=cwd or ROOT, input=input,
        text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=check,
    )


def resolved_ref(ref):
    result = git("rev-parse", "--verify", "--quiet", ref, check=False)
    return result.stdout.strip() if result.returncode == 0 else None


def staged_roadmap(record):
    candidates = record.get("host_candidates", {})
    if not isinstance(candidates, dict) or any(
        name not in HOST_IMPLEMENTATIONS or not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha)
        for name, sha in candidates.items()
    ):
        raise RuntimeError("Invalid host candidate record")
    implemented = {HOST_IMPLEMENTATIONS[name] for name in candidates}
    return [stage for stage in ROADMAP if stage.name not in implemented]


def camera_candidate(record, stage):
    pinned = record.get("host_candidates", {}).get(stage.name)
    return pinned if pinned is not None else record["apk"]["signed_debug_sha256"]


def latest_checkpoint():
    published = resolved_ref(REF)
    if not published:
        tags = git("tag", "--list", "alpha-dev/v*", "--sort=-version:refname").stdout.splitlines()
        tag = next((tag for tag in tags if re.fullmatch(r"alpha-dev/v\d{4,}", tag)), None)
        published = resolved_ref(f"refs/tags/{tag}^{{commit}}") if tag else None
    if not published:
        return None, {}
    record = json.loads(git("show", f"{published}:{RECORD}").stdout)
    completed = record["completed"]
    prefix = [stage.name for stage in staged_roadmap(record)[:len(completed)]]
    if (completed != prefix or not re.fullmatch(r"[0-9a-f]{32}", record["run_id"])
            or not record["apk"]["unsigned_clean_builds_identical"]):
        raise RuntimeError("Invalid checkpoint record")
    if not resolved_ref(REF):
        git("update-ref", REF, published, "0" * len(published))
    return published, record


def verify_observations(manifest, stage, candidate):
    data = json.loads(manifest.read_text())
    if (data["model"], data["firmware"], data["candidate_sha256"]) != ("ILCE-7M2", "4.01", candidate):
        raise Blocked("Physical evidence must match the target and the preceding candidate APK")
    if not isinstance(data["operator"], str) or not data["operator"].strip():
        raise Blocked("Physical evidence needs a named operator")
    checks = data["checks"]
    if set(checks) != set(stage.evidence):
        raise Blocked(f"Physical evidence needs checks {' '.join(stage.evidence)}")
    hashes = set()
    for name, entry in checks.items():
        path = (manifest.parent / entry["path"]).resolve(strict=True)
        if (not path.is_relative_to(manifest.parent.resolve()) or not path.is_file()
                or not path.stat().st_size or entry["outcome"] != "pass"):
            raise Blocked(f"Review the physical observation for {name}")
        actual = digest(path)
        if actual != entry["sha256"] or actual in hashes:
            raise Blocked(f"Physical observation hash mismatch or reuse for {name}")
        hashes.add(actual)
    return {
        "manifest_sha256": digest(manifest),
        "candidate_sha256": candidate,
        "operator": data["operator"],
        "checks": checks,
        "operator_reported": True,
        "independently_verified": False,
    }


class Runner:
    def __init__(self, storage, inputs, lock):
        self.storage = storage
        self.inputs = inputs
        self.lock = lock
        self.status_path = storage / "state.json"

    def status(self, **fields):
        old = self.state
        record = {"updated_at": now(), **fields}
        if {key: value for key, value in old.items() if key != "updated_at"} == fields:
            return
        write_json(self.status_path, record)
        print(json.dumps(record), flush=True)

    @property
    def state(self):
        return json.loads(self.status_path.read_text()) if self.status_path.exists() else {}

    def command(self, args, tree, log, prompt=None):
        if STOPPING:
            raise Interrupted()
        print(f"{now()} {log.name}", flush=True)
        with log.open("w") as stream:
            child = subprocess.Popen(
                args, cwd=tree, stdout=stream, stderr=subprocess.STDOUT,
                stdin=subprocess.PIPE if prompt else subprocess.DEVNULL,
                start_new_session=True, pass_fds=(self.lock.fileno(),),
                text=True,
            )
            try:
                payload = prompt
                while True:
                    try:
                        child.communicate(input=payload, timeout=0.5)
                        break
                    except subprocess.TimeoutExpired:
                        payload = None
                        if STOPPING:
                            raise Interrupted()
            except BaseException:
                self.terminate(child)
                raise
        if child.returncode:
            raise CommandFailed(log, child.returncode)
        if STOPPING:
            raise Interrupted()

    @staticmethod
    def terminate(child):
        try:
            os.killpg(child.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:
            pass
        # A descendant can survive after the immediate child exits.
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        child.wait()

    def implement(self, tree, stage, output, failure):
        codex = shutil.which("codex")
        if not codex:
            raise Blocked("Codex CLI is required for source implementation phases")
        prompt = f"""Develop ALPHA UNLOCKED for the Sony ILCE-7M2, firmware 4.01.
Current roadmap phase: {stage.name}. Goal: {stage.goal}
Read the existing source, relevant release evidence, quality policy and known limitations.
Read the preceding checkpoint record and relevant operator logs under {self.inputs} when present.
Select the highest-value unfinished requirement you can implement and verify in this phase.
Implement working code through the normal app entry points and regression tests under tests/.
Only edit Java files under OM-Kamera-A7II/app/src/main/java and tests/ ending in .java.
Use only established camera interfaces and preserve factory protections. No root, firmware
modifications, exploits, security bypass, remote/device actions, or invented capability evidence.
Do not edit Git refs, the automation, Gradle, APK artifacts, or the validation harness.
Use bash test.sh for host checks. The runner will independently test, build, and checkpoint.
Previous attempt failure: {failure or "none"}. See sibling attempt logs in {output.parent}.
Respond with a JSON object with keys summary (string), limitations (array of strings), and
phase_complete (boolean, true only when the phase's software requirements are addressed).
The separate on-camera validation phase remains required."""
        result = output / "implementation.json"
        schema = output / "agent-schema.json"
        write_json(schema, {
            "type": "object",
            "properties": {"summary": {"type": "string"},
                           "limitations": {"type": "array", "items": {"type": "string"}},
                           "phase_complete": {"type": "boolean"}},
            "required": ["summary", "limitations", "phase_complete"], "additionalProperties": False,
        })
        args = [codex, "-a", "never", "exec", "--sandbox", "workspace-write", "--ephemeral",
                "--output-schema", str(schema), "--output-last-message", str(result), "-"]
        # Codex writes the schema output from the parent CLI, outside the agent's writable tree.
        self.command(args, tree, output / "agent.log", prompt=prompt)
        response = json.loads(result.read_text())
        if not isinstance(response.get("phase_complete"), bool) or not response.get("summary"):
            raise RuntimeError("Codex returned an incomplete implementation report")
        self.review_changes(tree)
        return response

    @staticmethod
    def review_changes(tree):
        tracked = git("diff", "--name-only", "-z", "HEAD", cwd=tree).stdout
        untracked = git("ls-files", "--others", "--exclude-standard", "-z", cwd=tree).stdout
        paths = {path for path in (tracked + untracked).split("\0") if path}
        application = "OM-Kamera-A7II/app/src/main/java/"
        allowed = (application, "tests/")
        if any(not path.startswith(allowed) or not path.endswith(".java")
               or (tree / path).is_symlink() for path in paths):
            raise RuntimeError("Implementation changed files outside its Java source and test scope")
        if not any(path.startswith(application) for path in paths) or not any(
                path.startswith("tests/") and (tree / path).is_file() for path in paths):
            raise RuntimeError("Implementation must include app source and regression test changes")
        git("diff", "--check", "HEAD", cwd=tree)

    def attempt(self, tree, stage, prior, output, attempt_number, failure):
        result = {
            "summary": stage.goal,
            "limitations": ["Host validation does not establish on-camera compatibility."],
            "phase_complete": True,
        }
        repair_raw = stage.name == "9-raw" and attempt_number > 1 and bool(
            (failure or "").startswith("raw.json exited 1") or git("status", "--porcelain", cwd=tree).stdout
        )
        if stage.implement or repair_raw:
            result = self.implement(tree, stage, output, failure)
        if stage.name == "9-raw":
            manifest = self.inputs / "sprint9-raw.json"
            try:
                self.command([sys.executable, "camera_dev/raw_check.py", str(manifest),
                              "--firmware", "4.01"], tree, output / "raw.json")
            except CommandFailed as error:
                if error.returncode == 2:
                    raise Blocked((output / "raw.json").read_text().strip()) from error
                raise
        elif stage.evidence:
            try:
                observation = verify_observations(
                    self.inputs / f"sprint{stage.name.split('-')[0]}-camera.json",
                    stage, camera_candidate(prior, stage),
                )
            except (KeyError, OSError, TypeError, ValueError) as error:
                raise Blocked(f"Physical evidence cannot be verified: {error}") from error
            write_json(output / "observations.json", observation)

        self.command(["bash", "test.sh"], tree, output / "java.log")
        self.command([sys.executable, "-m", "pytest", "-q", "computational", "camera_dev"],
                     tree, output / "python.log")
        self.command([sys.executable, "camera_dev/build_verify.py", str(output)],
                     tree, output / "build-verify.log")
        if stage.implement or repair_raw:
            self.review_changes(tree)
        return result

    def checkpoint(self, tree, stage, previous, base, published, output, run_id, result):
        if STOPPING:
            raise Interrupted()
        version = previous.get("version", 0) + 1
        completed = list(previous.get("completed", []))
        if result["phase_complete"]:
            completed.append(stage.name)
        artifacts = {entry.name: digest(entry) for entry in sorted(output.iterdir()) if entry.is_file()}
        record = {
            "version": version, "stage": stage.name, "completed": completed, "base": base,
            "created_at": now(), "run_id": run_id, "result": result,
            "apk": json.loads((output / "apk.json").read_text()), "evidence_sha256": artifacts,
        }
        if "host_candidates" in previous:
            record["host_candidates"] = previous["host_candidates"]
        path = tree / RECORD
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json(path, record)
        git("add", "--all", cwd=tree)
        git("-c", "user.name=ALPHA UNLOCKED Runner", "-c", "user.email=alpha-dev@localhost",
            "-c", "commit.gpgsign=false", "commit", "-m", f"Checkpoint {version}: Sprint {stage.name}", cwd=tree)
        head = git("rev-parse", "HEAD", cwd=tree).stdout.strip()
        tag = f"refs/tags/alpha-dev/v{version:04d}"
        git("update-ref", "--stdin", input=(
            f"start\nupdate {REF} {head} {published or '0' * len(base)}\n"
            f"create {tag} {head}\nprepare\ncommit\n"
        ))
        return head, version

    def cycle(self):
        published, previous = latest_checkpoint()
        if previous:
            old_tree = self.storage / "runs" / previous["run_id"] / "tree"
            if old_tree.is_dir():
                git("worktree", "remove", "--force", str(old_tree))
        base = published or resolved_ref("HEAD")
        completed = previous.get("completed", [])
        stage = next((stage for stage in staged_roadmap(previous) if stage.name not in completed), None)
        if stage is None:
            self.status(phase="complete", checkpoint=published)
            return "complete"

        if stage.name == "9-raw" or stage.evidence:
            name = "sprint9-raw.json" if stage.name == "9-raw" else f"sprint{stage.name.split('-')[0]}-camera.json"
            manifest = self.inputs / name
            if not manifest.is_file():
                self.status(phase="blocked", stage=stage.name, checkpoint=published,
                            reason=f"Waiting for {manifest}")
                return "blocked"
            input_hash = digest(manifest)
        else:
            input_hash = None

        old = self.state
        same = (old.get("stage"), old.get("base"), old.get("input_sha256")) == (stage.name, base, input_hash)
        retry_file = self.storage / "retry-request.json"
        retry = same and retry_file.exists() and json.loads(retry_file.read_text()).get("run_id") == old.get("run_id")
        if retry:
            retry_file.unlink()
        if same and old.get("phase") == "failed":
            if not retry:
                return "failed"
            old = {**old, "attempt": 0}
        if same and not retry and old.get("phase") == "waiting" and stage.name == "9-raw" and old.get("reason", "").startswith("RAW input rejected"):
            return "blocked"
        run_id = old["run_id"] if same else uuid.uuid4().hex
        run = self.storage / "runs" / run_id
        run.mkdir(parents=True, exist_ok=True)
        tree = run / "tree"
        if not tree.exists():
            git("worktree", "add", "--detach", str(tree), base)
        else:
            local = git("rev-parse", "HEAD", cwd=tree).stdout.strip()
            if local != base:
                # Recover a commit interrupted before the validation ref was published.
                recovery = json.loads(git("show", f"{local}:{RECORD}", cwd=tree).stdout)
                if recovery["base"] != base or recovery["run_id"] != run_id:
                    raise RuntimeError("The managed worktree changed outside this run")
                git("reset", "--mixed", base, cwd=tree)
            if (tree / RECORD).exists():
                if previous:
                    git("restore", "--staged", "--worktree", "--", RECORD, cwd=tree)
                else:
                    git("rm", "--cached", "--force", "--ignore-unmatch", "--", RECORD, cwd=tree)
                    (tree / RECORD).unlink()

        attempt = old.get("attempt", 0) if same else 0
        if same and old.get("phase") == "running":
            attempt -= 1  # Re-run an interrupted attempt, preserving usable source edits.
        failure = old.get("reason") if same else None
        fields = dict(stage=stage.name, base=base, run_id=run_id, input_sha256=input_hash,
                      checkpoint=published)
        for number in range(attempt + 1, MAX_ATTEMPTS + 1):
            if STOPPING:
                raise Interrupted()
            output = Path(tempfile.mkdtemp(prefix=f"attempt-{number}-", dir=run))
            self.status(phase="running", attempt=number, evidence=str(output), **fields)
            try:
                result = self.attempt(tree, stage, previous, output, number, failure)
            except Interrupted:
                raise
            except Blocked as error:
                self.status(phase="waiting", reason=str(error), attempt=number - 1, **fields)
                return "blocked"
            except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
                failure = str(error)
                if isinstance(error, subprocess.CalledProcessError):
                    failure += f" {error.stderr.strip()}"
                self.status(phase="failed" if number == MAX_ATTEMPTS else "retrying",
                            attempt=number, reason=failure, evidence=str(output), **fields)
                pause(2 ** number)
                continue
            head, version = self.checkpoint(tree, stage, previous, base, published, output, run_id, result)
            self.status(phase="checkpointed", stage=stage.name, checkpoint=head,
                        version=version, evidence=str(output))
            git("worktree", "remove", "--force", str(tree))
            return "checkpointed"
        return "failed"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "once", "status", "retry"))
    parser.add_argument("--inputs", type=Path, default=ROOT / ".alpha-inputs")
    arguments = parser.parse_args()
    if java_home := os.environ.get("JAVA_HOME"):
        os.environ["PATH"] = os.pathsep.join((str(Path(java_home) / "bin"), os.environ.get("PATH", "")))
    for name in (signal.SIGTERM, signal.SIGINT):
        signal.signal(name, stop)

    try:
        if Path(git("rev-parse", "--show-toplevel").stdout.strip()).resolve() != ROOT:
            raise RuntimeError("Sprint 9 must be the root of its own Git checkout")
        common = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip())
        storage = common.parent / ".alpha-dev"
        storage.mkdir(exist_ok=True)
        with (common / "alpha-dev.lock").open("a") as lock:
            runner = Runner(storage, arguments.inputs.resolve(), lock)
            if arguments.action == "status":
                print(json.dumps(runner.state, indent=2))
                return 0
            if arguments.action == "retry":
                state = runner.state
                if state.get("phase") in ("failed", "waiting"):
                    write_json(storage / "retry-request.json", {"run_id": state["run_id"]})
                return 0
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                parser.exit(2, "A development runner already holds the project lock\n")
            if arguments.action == "run" and runner.state.get("phase") == "checkpointed":
                checkpoint_time = datetime.fromisoformat(runner.state["updated_at"])
                pause(INTERVAL - (datetime.now(timezone.utc) - checkpoint_time).total_seconds())
            while not STOPPING:
                outcome = runner.cycle()
                if arguments.action == "once":
                    return {"complete": 0, "checkpointed": 0, "blocked": 2, "failed": 1}[outcome]
                if outcome == "complete":
                    break
                pause(INTERVAL)
    except Interrupted:
        print("Stopped. The next invocation will recover the interrupted attempt.", flush=True)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        detail = error.stderr.strip() if isinstance(error, subprocess.CalledProcessError) else str(error)
        parser.exit(1, f"Development runner stopped: {detail}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
