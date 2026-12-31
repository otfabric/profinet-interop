# SPDX-License-Identifier: MIT
"""Unit tests of scripts/interop.py that need no Docker."""

import importlib.util
import os
import re
import shutil
import stat
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("interop", os.path.join(HERE, "interop.py"))
interop = importlib.util.module_from_spec(spec)
spec.loader.exec_module(interop)


class TestInterop(unittest.TestCase):
    def test_cases(self):
        cases = interop.load_cases()
        ids = [c["id"] for c in cases]
        self.assertEqual(len(ids), len(set(ids)))
        for c in cases:
            self.assertRegex(c["id"], r"^[a-z0-9][a-z0-9._-]*$")
            self.assertIn(c["client"], ("dcp-tool", "controller"))
            self.assertEqual(c["server"], "device")
        self.assertIn("dcp.identify", ids)
        self.assertIn("ar.connect", ids)

    def test_image_of(self):
        old = dict(os.environ)
        try:
            os.environ.pop("ADAPTER_IMAGE_pnio_rs", None)
            os.environ["TAG"] = "x"
            self.assertEqual(interop.image_of("pnio-rs"), "profinet-interop-pnio-rs:x")
            os.environ["ADAPTER_IMAGE_pnio_rs"] = "example/img:1"
            self.assertEqual(interop.image_of("pnio-rs"), "example/img:1")
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_json_lines(self):
        out = 'noise\n{"event":"start","mac":"aa"}\n{broken\n {"event":"stop"}\n'
        self.assertEqual(interop.json_lines(out), [{"event": "start", "mac": "aa"}, {"event": "stop"}])
        self.assertEqual(interop.norm_mac("AA-BB-CC-00-11-22"), "aa:bb:cc:00:11:22")

    def test_share_is_closed_to_other_users(self):
        old, interop.docker = interop.docker, lambda *a, **k: types.SimpleNamespace(returncode=0, stdout="", stderr="")
        try:
            net = interop.Net("t", 1)
        finally:
            interop.docker = old
        outer = os.path.dirname(net.share)
        self.assertEqual(stat.S_IMODE(os.stat(outer).st_mode), 0o700)
        self.addCleanup(shutil.rmtree, outer)
        # The containers write to the share; nobody else reaches it.
        self.assertEqual(stat.S_IMODE(os.stat(net.share).st_mode), 0o777)


RUNS_OTHER_CODE = r"(?m)^(?!\s*#).*?(\bpip3? install|\bdocker (run|build|buildx build)\b|(^|run: |[;&|] *)\s*\"?make )"


def workflow_problems(name, text):
    """What a workflow must not do: write from every job, run other code in a
    job that writes, publish packages off main, install without hashes, lose
    the exit code of a command piped to tee."""
    out = []
    top, jobs = text.split("\njobs:\n", 1)
    if re.search(r"(?m)^permissions: write-all|^  [a-z-]+: write", top):
        out.append("workflow-wide write")
    for job in re.split(r"(?m)^  (?=[A-Za-z0-9_-]+:$)", jobs):
        if re.search(r"(?m)^    permissions: write-all", job):
            out.append("a job may write everything")
        if re.search(r"(?m)^      (contents|packages): write", job):
            if re.search(RUNS_OTHER_CODE, job):
                out.append("a job that writes runs other code")
            if "packages: write" in job and "\n    if: github.ref == 'refs/heads/main'\n" not in job:
                out.append("packages published off main")
        for step in re.split(r"(?m)^      - ", job)[1:]:
            if "| tee" in step and "pipefail" not in step:
                out.append("tee without pipefail")
    if any("pip install" in line and "--require-hashes" not in line for line in text.splitlines()):
        out.append("pip without hashes")
    return sorted(set(out))


class TestWorkflows(unittest.TestCase):
    def test_workflows(self):
        d = os.path.join(HERE, "..", ".github", "workflows")
        for n in sorted(os.listdir(d)):
            with open(os.path.join(d, n), encoding="utf-8") as f:
                self.assertEqual(workflow_problems(n, f.read()), [], n)

    def test_own_images_check_the_architecture(self):
        d = os.path.join(HERE, "..", ".github", "workflows")
        own = [n for n in os.listdir(d) if n.startswith("own-")]
        self.assertTrue(own)
        for n in own:
            with open(os.path.join(d, n), encoding="utf-8") as f:
                self.assertIn('[ "${got}" = "${arch}" ] || { echo', f.read(), n)

    def test_bad_workflows(self):
        main = "    if: github.ref == 'refs/heads/main'\n"
        perm = "    permissions:\n      packages: write\n"
        for want, text in (
            ("workflow-wide write", "permissions:\n  contents: write\njobs:\n  a:\n"),
            ("workflow-wide write", "permissions: write-all\njobs:\n  a:\n"),
            ("a job may write everything", "on: push\njobs:\n  a:\n    permissions: write-all\n"),
            ("packages published off main", "on: push\njobs:\n  a:\n" + perm),
            ("a job that writes runs other code", "on: push\njobs:\n  a:\n" + main + perm + "      - run: scripts/retry.sh docker build .\n"),
            ("a job that writes runs other code", "on: push\njobs:\n  a:\n" + main + perm + "      - run: make images\n"),
            ("pip without hashes", "on: push\njobs:\n  a:\n      - run: pip install x\n"),
            ("tee without pipefail", "on: push\njobs:\n  a:\n      - run: make contract | tee x\n"),
        ):
            self.assertEqual(workflow_problems("x", "name: x\n" + text), [want], text)
