import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from scripts.generate_jmx import JMXComponentBuilder


class ResponseAssertionTest(unittest.TestCase):
    def patterns(self, assertion):
        collection = assertion.find("collectionProp[@name='Asserion.test_strings']")
        self.assertIsNotNone(collection)
        self.assertGreater(len(collection), 0)
        self.assertTrue(all(child.tag == "stringProp" for child in collection))
        return [child.text for child in collection]

    def test_templates(self):
        templates = Path(__file__).resolve().parents[1] / "assets" / "templates"
        values = {}
        for path in templates.glob("*.jmx"):
            with self.subTest(template=path.name):
                values[path.name] = [
                    self.patterns(a) for a in ET.parse(path).iter("ResponseAssertion")
                ]
        self.assertEqual(values["base.jmx"], [["200"]])
        self.assertIn(["401", "token"], values["auth_flow.jmx"])

    def test_generated_patterns(self):
        patterns = ["200", "a&b", "401"]
        assertion = JMXComponentBuilder.build_response_assertion(patterns=patterns)
        self.assertEqual(self.patterns(assertion), patterns)


if __name__ == "__main__":
    unittest.main()
