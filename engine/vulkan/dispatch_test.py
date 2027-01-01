from pathlib import Path
import re
import shutil
import tempfile
import unittest
from unittest.mock import patch

import dispatch


class DispatchBindings(unittest.TestCase):
    def test_every_contract_method_has_one_binding_or_special_implementation(self):
        text = (dispatch.HERE / 'calls.blood').read_text(encoding='utf-8')
        contract = text.split('pub service Vk {', 1)[1].split('pub extern service Exports {', 1)[0]
        required = set(re.findall(r'\bfn (\w+)\(', contract))
        self.assertEqual({op['name'] for op in dispatch.bindings()} | {'load', 'device_calls'}, required | {'create_x11_surface', 'create_wayland_surface'})
        with self.assertRaises(ValueError):
            dispatch.bindings(text.replace('/// vkCreateBuffer.', '/// missing comment.'))

    def test_instance_device_queue_and_command_dispatch_scopes(self):
        ops = {op['name']: op for op in dispatch.bindings()}
        for name in ['instance_version', 'create_instance', 'instance_address']:
            self.assertEqual(ops[name]['scope'], 0)
        for name in ['create_device', 'card_features', 'destroy_surface', 'create_wayland_surface']:
            self.assertEqual(ops[name]['scope'], 1)
        for name in ['map', 'submit', 'end', 'copy_buffer', 'present']:
            self.assertEqual(ops[name]['scope'], 2)
        self.assertIn('out: u64', ops['map']['raw'])
        self.assertIn('pieces: u64', ops['copy_buffer']['raw'])

    def test_generation_is_reproducible_without_rewriting_manual_code(self):
        names = ['calls.blood', 'guarded.blood', 'loader.blood']
        original = {name: (dispatch.HERE / name).read_bytes() for name in names}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in names:
                shutil.copyfile(dispatch.HERE / name, root / name)
            with patch.object(dispatch, 'HERE', root):
                dispatch.generate()
                first = {name: (root / name).read_bytes() for name in names}
                dispatch.generate()
                self.assertEqual(first, {name: (root / name).read_bytes() for name in names})
            for name in names:
                self.assertEqual(first[name].replace(b'\r\n', b'\n'), original[name].replace(b'\r\n', b'\n'))

    def test_device_forwarders_use_immutable_functions_without_a_lock_or_owner_search(self):
        source = (dispatch.HERE / 'loader.blood').read_text(encoding='utf-8')
        for op in dispatch.bindings():
            if op['scope'] != 2 or op['name'] == 'destroy_device':
                continue
            body = source.split('    fn ' + op['name'] + '(', 1)[1].split('\n    }', 1)[0]
            self.assertIn('by: DeviceCalls', body)
            self.assertIn('by.on[', body)
            for forbidden in ['with_mutex', 'parent_of', 'entry_table', 'dispatch_point', 'table_address']:
                self.assertNotIn(forbidden, body, op['name'])


if __name__ == '__main__':
    unittest.main()
