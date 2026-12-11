import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from flightcheck.doctor import run_doctor, format_report
from flightcheck.lint import lint_source
from flightcheck.scaffold import scaffold


class DoctorTest(unittest.TestCase):
    def test_report_shape(self):
        checks = run_doctor()
        names = {c.name for c in checks}
        self.assertIn("QNX_HOST", names)
        self.assertIn("qcc", names)
        self.assertIn("Summary:", format_report(checks))


class LintTest(unittest.TestCase):
    def test_flags_busy_wait_and_sleep(self):
        src = "int main() {\n  while (1) {\n    sleep(1);\n  }\n}\n"
        rules = {f.rule for f in lint_source(src)}
        self.assertIn("FC002-busy-wait", rules)
        self.assertIn("FC003-sleep-in-rt-path", rules)

    def test_clean_server_passes(self):
        src = ("/* priority inheritance stays on by default */\n"
               "int chid = ChannelCreate(0);\n"
               "if (chid == -1) { return 1; }\n"
               "while (1) {\n  int r = MsgReceive(chid, buf, 10, NULL);\n}\n")
        self.assertEqual(lint_source(src), [])

    def test_clean_name_attach_server_passes(self):
        src = ("/* priority inheritance stays on by default */\n"
               "name_attach_t *attach = name_attach(0, \"demo\", 0);\n"
               "if (attach == NULL) { return 1; }\n"
               "while (1) {\n  int r = MsgReceive(attach->chid, buf, 10, NULL);\n}\n")
        self.assertEqual(lint_source(src), [])

    def test_name_attach_without_msgreceive_flags_fc006(self):
        src = ("name_attach_t *attach = name_attach(0, \"demo\", 0);\n"
               "if (attach == NULL) { return 1; }\n")
        rules = {f.rule for f in lint_source(src)}
        self.assertIn("FC006-no-msgreceive", rules)


class ScaffoldTest(unittest.TestCase):
    def test_scaffold_writes_qnx_files_and_lints_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = scaffold(tmp, "demo_server")
            main_c = open(os.path.join(target, "main.c")).read()
            self.assertIn("name_attach", main_c)
            self.assertIn("MsgReceive", main_c)
            self.assertIn("MsgReply", main_c)
            client_c = open(os.path.join(target, "heartbeat_client.c")).read()
            self.assertIn("name_open", client_c)
            self.assertIn("MsgSend", client_c)
            self.assertIn("FLIGHTCHECK-CLIENT: sent ping, got %s", client_c)
            self.assertIn('"ping"', client_c)
            makefile = open(os.path.join(target, "Makefile")).read()
            self.assertIn("qcc", makefile)
            self.assertIn("gcc_ntox86_64", makefile)
            self.assertIn("heartbeat_client", makefile)
            self.assertEqual(lint_source(main_c), [],
                             "the scaffolded server must pass flightcheck check with no findings")
            self.assertEqual(lint_source(client_c), [],
                             "the scaffolded client must pass flightcheck check with no findings")

    def test_scaffold_with_path_uses_bare_binary_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = scaffold(tmp, "apps/heartbeat_server")
            self.assertEqual(target, os.path.join(tmp, "apps/heartbeat_server"))
            makefile = open(os.path.join(target, "Makefile")).read()
            self.assertIn("TARGET = heartbeat_server", makefile)
            self.assertNotIn("TARGET = apps/", makefile)


if __name__ == "__main__":
    unittest.main()
