import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from scripts.generate_jmx import JMXGenerator


class GlobalAssertionTest(unittest.TestCase):
    def test_cli_assertions_apply_once_to_the_whole_thread_group(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "generate_jmx.py"
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "plan.jmx"
            subprocess.run([
                sys.executable, str(script), "--build", "--output", str(output),
                "--http-sampler", "name=First,path=/first",
                "--http-sampler", "name=Second,path=/second",
                "--assertion", "type=response,field=code,pattern=201",
                "--assertion", "type=duration,duration_ms=750",
            ], check=True, stdout=subprocess.PIPE)
            group = ET.parse(output).find("./hashTree/hashTree/hashTree")
        self.assertEqual(len(group.findall("HTTPSamplerProxy")), 2)
        self.assertEqual(len(group.findall("ResponseAssertion")), 1)
        self.assertEqual(len(group.findall(".//ResponseAssertion")), 1)
        self.assertEqual(group.findtext("ResponseAssertion/collectionProp/stringProp"), "201")
        self.assertEqual(group.findtext("DurationAssertion/stringProp"), "750")

    def test_local_and_global_assertions_keep_their_scope(self):
        plan = JMXGenerator.build_dynamic(
            params={}, http_samplers=[{"path": "/", "assertions": [{"patterns": ["202"]}]}],
            assertions=[{"type": "response", "patterns": "200"}],
        )
        group = ET.fromstring(plan).find("./hashTree/hashTree/hashTree")
        path = "ResponseAssertion/collectionProp/stringProp"
        self.assertEqual([p.text for p in group.findall(path)], ["200"])
        self.assertEqual(group.findtext("hashTree/" + path), "202")
