import json
import subprocess
import sys

import pytest

import development as dev


@pytest.fixture
def repository(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    root.mkdir()
    monkeypatch.setattr(dev, "ROOT", root)
    monkeypatch.setattr(dev, "pause", lambda seconds: None)
    dev.git("init", "-b", "main")
    (root / "seed.txt").write_text("baseline")
    dev.git("add", "seed.txt")
    dev.git("-c", "user.name=Test", "-c", "user.email=test@localhost", "-c", "commit.gpgsign=false",
            "commit", "-m", "baseline")
    storage = root / ".git" / "alpha-test"
    storage.mkdir()
    with (storage / "test.lock").open("a") as lock:
        yield dev.Runner(storage, tmp_path / "inputs", lock)


def verify_stub(tree, stage, previous, output, number, failure):
    dev.write_json(output / "apk.json", {"signed_debug_sha256": "a" * 64,
                                        "unsigned_clean_builds_identical": True})
    return {"phase_complete": True, "summary": stage.goal, "limitations": []}


def test_checkpoint_is_atomic_and_next_stage_waits(repository, monkeypatch):
    monkeypatch.setattr(repository, "attempt", verify_stub)
    original = dev.resolved_ref("HEAD")
    assert repository.cycle() == "checkpointed"
    checkpoint = dev.resolved_ref(dev.REF)
    assert checkpoint == dev.resolved_ref("refs/tags/alpha-dev/v0001")
    assert dev.resolved_ref("HEAD") == original
    assert json.loads(dev.git("show", f"{checkpoint}:{dev.RECORD}").stdout)["completed"] == ["9-apk"]
    dev.git("update-ref", "-d", dev.REF)
    assert repository.cycle() == "blocked"
    assert dev.resolved_ref(dev.REF) == checkpoint
    assert repository.state["stage"] == "9-raw"


def test_failed_cycle_is_bounded_and_keeps_baseline(repository, monkeypatch):
    calls = []

    def fail(tree, stage, previous, output, number, failure):
        calls.append(number)
        raise RuntimeError("test failure")

    monkeypatch.setattr(repository, "attempt", fail)
    assert repository.cycle() == repository.cycle() == "failed"
    assert calls == [1, 2, 3]
    assert dev.resolved_ref(dev.REF) is None


def test_interruption_resumes_same_attempt(repository, monkeypatch):
    def interrupt(tree, stage, previous, output, number, failure):
        (tree / "partial.txt").write_text("recoverable")
        raise dev.Interrupted()

    monkeypatch.setattr(repository, "attempt", interrupt)
    with pytest.raises(dev.Interrupted):
        repository.cycle()
    run = repository.state["run_id"]

    def resume(tree, stage, previous, output, number, failure):
        assert number == 1
        assert tree.parent.name == run
        assert (tree / "partial.txt").read_text() == "recoverable"
        return verify_stub(tree, stage, previous, output, number, failure)

    monkeypatch.setattr(repository, "attempt", resume)
    assert repository.cycle() == "checkpointed"


def test_child_retains_lock_after_parent_handle_closes(tmp_path):
    # The command retains the shared lock descriptor during an ungraceful parent exit.
    lock_path = tmp_path / "runner.lock"
    with lock_path.open("a") as lock:
        dev.fcntl.flock(lock, dev.fcntl.LOCK_EX | dev.fcntl.LOCK_NB)
        child = subprocess.Popen(
            [sys.executable, "-c", "import sys; sys.stdin.read()"],
            stdin=subprocess.PIPE, pass_fds=(lock.fileno(),),
        )
    try:
        with lock_path.open("a") as other:
            with pytest.raises(BlockingIOError):
                dev.fcntl.flock(other, dev.fcntl.LOCK_EX | dev.fcntl.LOCK_NB)
    finally:
        child.communicate(timeout=5)


def test_physical_evidence_binds_observations_to_candidate(tmp_path):
    stage = dev.ROADMAP[3]
    manifest = tmp_path / "physical.json"
    checks = {}
    for name in stage.evidence:
        log = tmp_path / name
        log.write_text(name)
        checks[name] = dict(path=log.name, outcome="pass", sha256=dev.digest(log))
    data = dict(model="ILCE-7M2", firmware="4.01", candidate_sha256="a" * 64,
                operator="Camera operator", checks=checks)
    dev.write_json(manifest, data)
    assert dev.verify_observations(manifest, stage, "a" * 64)["operator_reported"]
    with pytest.raises(dev.Blocked):
        dev.verify_observations(manifest, stage, "b" * 64)
    (tmp_path / stage.evidence[0]).write_text("edited")
    with pytest.raises(dev.Blocked):
        dev.verify_observations(manifest, stage, "a" * 64)


def test_host_delivery_preserves_raw_and_camera_gates(repository, monkeypatch):
    original = dev.resolved_ref("HEAD")
    record_path = dev.ROOT / dev.RECORD
    record_path.parent.mkdir(parents=True)
    candidates = {"10-camera": "a" * 64, "11-camera": "b" * 64, "12-camera": "c" * 64}
    artifact = {"signed_debug_sha256": "c" * 64, "unsigned_clean_builds_identical": True}
    dev.write_json(record_path, {
        "version": 1, "completed": ["9-apk"], "run_id": "f" * 32,
        "apk": artifact, "host_candidates": candidates, "base": original,
    })
    dev.git("add", dev.RECORD)
    dev.git("-c", "user.name=Test", "-c", "user.email=test@localhost", "-c", "commit.gpgsign=false",
            "commit", "-m", "host delivery")
    dev.git("update-ref", dev.REF, "HEAD")
    assert repository.cycle() == "blocked"
    assert repository.state["stage"] == "9-raw"

    repository.inputs.mkdir()
    (repository.inputs / "sprint9-raw.json").write_text("mock for this lifecycle test")
    monkeypatch.setattr(repository, "attempt", verify_stub)
    assert repository.cycle() == "checkpointed"
    assert repository.cycle() == "blocked"
    assert repository.state["stage"] == "10-camera"
    _, record = dev.latest_checkpoint()
    assert record["host_candidates"] == candidates
    assert dev.camera_candidate(record, dev.ROADMAP[3]) == "a" * 64
