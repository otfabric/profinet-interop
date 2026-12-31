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


def workflow_problems(name, text):
    """What a workflow must not do: write from every job, install in a job that writes, install without hashes."""
    out = []
    top, jobs = text.split("\njobs:\n", 1)
    if re.search(r"(?m)^  [a-z-]+: write", top):
        out.append(name + ": workflow-wide write")
    for job in re.split(r"(?m)^  (?=[a-z0-9-]+:$)", jobs):
        if re.search(r"(?m)^      (contents|packages): write", job) and re.search(r"(?m)^\s*(- )?(run: )?\"?(pip install|docker (run|build) |make )", job):
            out.append(name + ": a job that writes runs other code")
    if any("pip install" in l and "--require-hashes" not in l for l in text.splitlines()):
        out.append(name + ": pip without hashes")
    return out


class TestWorkflows(unittest.TestCase):
    def test_workflows(self):
        d = os.path.join(HERE, "..", ".github", "workflows")
        for n in sorted(os.listdir(d)):
            with open(os.path.join(d, n), encoding="utf-8") as f:
                self.assertEqual(workflow_problems(n, f.read()), [])


if __name__ == "__main__":
    unittest.main()
