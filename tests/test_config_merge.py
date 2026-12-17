import tomllib
import unittest

from scripts.config_merge import merge_config, restore_config


PROFILE = b'''model = "profile-model"
model_reasoning_effort = "high"
approval_policy = "on-request"
sandbox_mode = "workspace-write"

[agents]
enabled = true
max_concurrent_threads_per_session = 4
default_subagent_model = "sub-model"
default_subagent_reasoning_effort = "medium"
'''


class ConfigMergeTests(unittest.TestCase):
    def test_fresh_project_is_exact_profile(self):
        self.assertEqual(merge_config(b"", PROFILE, global_install=False), PROFILE)

    def test_preserves_comments_unrelated_values_and_permissions(self):
        current = b'''# keep this comment
model = "old" # model comment
model_reasoning_effort = "low"
sandbox_mode = "danger-full-access"
approval_policy = "never"
service_tier = "fast" # unrelated

[agents]
enabled = false
max_threads = 2 # legacy spelling
custom = "leave me"
'''
        result = merge_config(current, PROFILE, global_install=False)
        parsed = tomllib.loads(result.decode())
        self.assertEqual(parsed["model"], "profile-model")
        self.assertEqual(parsed["sandbox_mode"], "danger-full-access")
        self.assertEqual(parsed["approval_policy"], "never")
        self.assertEqual(parsed["service_tier"], "fast")
        self.assertEqual(parsed["agents"]["max_threads"], 4)
        self.assertEqual(parsed["agents"]["custom"], "leave me")
        self.assertIn(b"# keep this comment", result)
        self.assertIn(b"# model comment", result)
        self.assertIn(b"max_threads = 4 # legacy spelling", result)

    def test_global_install_leaves_permissions_alone_including_fresh(self):
        empty = merge_config(b"", PROFILE, global_install=True)
        self.assertNotIn(b"sandbox_mode", empty)
        self.assertNotIn(b"approval_policy", empty)
        current = b'model = "old"\nsandbox_mode = "danger-full-access"\napproval_policy = "never"\n'
        result = merge_config(current, PROFILE, global_install=True)
        parsed = tomllib.loads(result.decode())
        self.assertEqual(parsed["sandbox_mode"], "danger-full-access")
        self.assertEqual(parsed["approval_policy"], "never")

    def test_thread_limit_uses_canonical_key_unless_existing_alias_is_present(self):
        fresh_global = tomllib.loads(merge_config(b"", PROFILE, global_install=True).decode())
        self.assertEqual(fresh_global["agents"]["max_concurrent_threads_per_session"], 4)
        existing = b'model = "old"\n[agents]\nenabled = false\n'
        merged = tomllib.loads(merge_config(existing, PROFILE, global_install=True).decode())
        self.assertEqual(merged["agents"]["max_concurrent_threads_per_session"], 4)
        original = b'[agents]\nmax_threads = 2\n'
        installed = merge_config(original, PROFILE, global_install=True)
        restored = tomllib.loads(restore_config(installed, installed, original, global_install=True).decode())
        self.assertEqual(restored["agents"]["max_threads"], 2)

    def test_repeated_merge_and_restore_exact_when_unchanged(self):
        original = b'model = "local"\nservice_tier = "fast"\n'
        installed = merge_config(original, PROFILE, global_install=False)
        self.assertEqual(merge_config(installed, PROFILE, global_install=False), installed)
        self.assertEqual(restore_config(installed, installed, original, global_install=False), original)

    def test_restore_keeps_unrelated_edits_and_reverts_owned(self):
        original = b'model = "local"\nservice_tier = "fast"\n[agents]\nenabled = false\n'
        installed = merge_config(original, PROFILE, global_install=False)
        current = installed.replace(b'service_tier = "fast"', b'service_tier = "slow"')
        restored = restore_config(current, installed, original, global_install=False)
        parsed = tomllib.loads(restored.decode())
        self.assertEqual(parsed["model"], "local")
        self.assertEqual(parsed["service_tier"], "slow")
        self.assertFalse(parsed["agents"]["enabled"])

    def test_restore_conflicts_on_changed_or_deleted_managed_setting(self):
        original = b'model = "local"\n'
        installed = merge_config(original, PROFILE, global_install=False)
        for current in (installed.replace(b'"profile-model"', b'"user-model"'),
                        installed.replace(b'model = "profile-model"\n', b"")):
            with self.subTest(current=current), self.assertRaisesRegex(ValueError, "conflict"):
                restore_config(current, installed, original, global_install=False)

        already_profiled = PROFILE.replace(b'approval_policy = "on-request"\n', b"")
        installed = merge_config(already_profiled, PROFILE, global_install=False)
        changed = installed.replace(b'model = "profile-model"', b'model = "edited"')
        with self.assertRaisesRegex(ValueError, "conflict"):
            restore_config(changed, installed, already_profiled, global_install=False)

    def test_unsupported_owned_layout_fails_safely(self):
        current = b'model = { value = "nested" }\n'
        with self.assertRaises(ValueError):
            merge_config(current, PROFILE, global_install=False)


if __name__ == "__main__":
    unittest.main()
