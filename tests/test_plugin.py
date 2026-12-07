"""Boundary tests with NVDA/wx stubs; physical display testing is separate."""
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]


class PluginTests(unittest.TestCase):
    def setUp(self):
        wx = SimpleNamespace(Dialog=object, CallAfter=Mock())
        self.modules = {
            'api': SimpleNamespace(getFocusObject=Mock(return_value=SimpleNamespace(windowHandle=42)), copyToClip=Mock(return_value=True)),
            'globalPluginHandler': SimpleNamespace(GlobalPlugin=object),
            'globalVars': SimpleNamespace(appArgs=SimpleNamespace(secure=False)),
            'gui': SimpleNamespace(messageBox=Mock()),
            'inputCore': SimpleNamespace(manager=SimpleNamespace(isInputHelpActive=False), decide_executeGesture=Mock()),
            'ui': SimpleNamespace(message=Mock()), 'wx': wx,
            'scriptHandler': SimpleNamespace(script=lambda **kwargs: lambda f: f),
        }
        self.patcher = patch.dict(sys.modules, self.modules)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)
        spec = importlib.util.spec_from_file_location('_nemeth_test_plugin', ROOT / 'addon/globalPlugins/nemethEditor/__init__.py', submodule_search_locations=[str(ROOT / 'addon/globalPlugins/nemethEditor')])
        self.module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = self.module
        self.addCleanup(lambda: sys.modules.pop(spec.name, None))
        self.addCleanup(lambda: sys.modules.pop(spec.name + '.translator', None))
        spec.loader.exec_module(self.module)
        self.plugin = self.module.GlobalPlugin()
        self.dialog = SimpleNamespace(input_handle=42, brf=SimpleNamespace(GetValue=lambda: False), insert_cell=Mock())
        self.plugin.dialog = self.dialog

    def test_raw_cell_intercepted(self):
        self.assertFalse(self.plugin.capture(SimpleNamespace(dots=3, space=False)))
        self.modules['wx'].CallAfter.assert_called_once_with(self.dialog.insert_cell, chr(0x2803))

    def test_space_intercepted(self):
        self.assertFalse(self.plugin.capture(SimpleNamespace(dots=0, space=True)))
        self.modules['wx'].CallAfter.assert_called_once_with(self.dialog.insert_cell, ' ')

    def test_commands_preserved(self):
        for gesture in (SimpleNamespace(dots=1, space=True), SimpleNamespace(dots=64, space=False), SimpleNamespace(), SimpleNamespace(dots=0, space=False)):
            self.assertTrue(self.plugin.capture(gesture))
        self.modules['wx'].CallAfter.assert_not_called()

    def test_focus_and_help_preserved(self):
        gesture = SimpleNamespace(dots=3, space=False)
        self.modules['api'].getFocusObject.return_value.windowHandle = 99
        self.assertTrue(self.plugin.capture(gesture))
        self.modules['api'].getFocusObject.return_value.windowHandle = 42
        self.modules['inputCore'].manager.isInputHelpActive = True
        self.assertTrue(self.plugin.capture(gesture))
        self.modules['wx'].CallAfter.assert_not_called()

    def test_closed_editor_does_not_capture(self):
        self.plugin.dialog = None
        self.assertTrue(self.plugin.capture(SimpleNamespace(dots=3)))

    def test_successful_conversion_copies_latex(self):
        dialog = SimpleNamespace(input=SimpleNamespace(GetValue=lambda: chr(0x2802)), brf=SimpleNamespace(GetValue=lambda: False), output=Mock())
        self.module.EditorDialog.convert(dialog, None)
        self.modules['api'].copyToClip.assert_called_once_with('1')
        dialog.output.SetValue.assert_called_once_with('1')

    def test_invalid_input_does_not_change_clipboard(self):
        self.modules['wx'].OK = 1
        self.modules['wx'].ICON_WARNING = 2
        dialog = SimpleNamespace(input=SimpleNamespace(GetValue=lambda: 'unsupported'), brf=SimpleNamespace(GetValue=lambda: False), output=Mock())
        self.module.EditorDialog.convert(dialog, None)
        self.modules['api'].copyToClip.assert_not_called()
        self.modules['gui'].messageBox.assert_called_once()
