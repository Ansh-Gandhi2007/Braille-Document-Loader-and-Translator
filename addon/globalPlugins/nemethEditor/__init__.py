"""NVDA entry point; the translator is independent of NVDA."""
import api
import globalPluginHandler
import globalVars
import gui
import inputCore
import ui
import wx
from scriptHandler import script
from .translator import translate, TranslationError


class EditorDialog(wx.Dialog):
    def __init__(self, parent, on_destroy):
        super().__init__(parent, title="Nemeth to LaTeX", size=(650, 450))
        self.on_destroy = on_destroy
        panel = wx.BoxSizer(wx.VERTICAL)
        panel.Add(wx.StaticText(self, label="&Nemeth braille input:"), 0, wx.ALL, 8)
        self.input = wx.TextCtrl(self, style=wx.TE_MULTILINE)
        panel.Add(self.input, 1, wx.EXPAND | wx.ALL, 8)
        self.brf = wx.CheckBox(self, label="Input is &BRF (ASCII braille)")
        panel.Add(self.brf, 0, wx.ALL, 8)
        panel.Add(wx.StaticText(self, label="LaTeX &result:"), 0, wx.ALL, 8)
        self.output = wx.TextCtrl(self, style=wx.TE_READONLY | wx.TE_MULTILINE)
        panel.Add(self.output, 1, wx.EXPAND | wx.ALL, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        convert = wx.Button(self, label="&Convert and copy")
        convert.Bind(wx.EVT_BUTTON, self.convert)
        convert.SetDefault()
        buttons.Add(convert, 0, wx.ALL, 8)
        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.Bind(wx.EVT_BUTTON, lambda evt: self.Close())
        buttons.Add(close, 0, wx.ALL, 8)
        panel.Add(buttons)
        self.SetSizer(panel)
        self.Bind(wx.EVT_CLOSE, self.close)
        self.Bind(wx.EVT_CHAR_HOOK, self.key)
        self.input.Bind(wx.EVT_TEXT, self.changed)
        self.brf.Bind(wx.EVT_CHECKBOX, self.changed)
        self.input_handle = self.input.GetHandle()

    def changed(self, evt):
        self.output.ChangeValue("")
        evt.Skip()

    def key(self, evt):
        if evt.GetKeyCode() == wx.WXK_ESCAPE:
            self.Close()
        elif evt.ControlDown() and evt.GetKeyCode() == wx.WXK_RETURN:
            self.convert(None)
        else:
            evt.Skip()

    def insert_cell(self, value):
        # Recheck focus after dispatch, so a queued cell cannot leak elsewhere.
        if self and wx.Window.FindFocus() is self.input and not self.brf.GetValue():
            self.input.WriteText(value)

    def convert(self, evt):
        try:
            result = translate(self.input.GetValue(), brf=self.brf.GetValue())
        except TranslationError as error:
            self.output.ChangeValue("")
            gui.messageBox(str(error), "Cannot convert Nemeth", wx.OK | wx.ICON_WARNING, self)
            return
        self.output.SetValue(result)
        if api.copyToClip(result):
            ui.message("LaTeX copied to clipboard")
        else:
            gui.messageBox("Clipboard unavailable. The result is in the LaTeX result box.",
                           "Nemeth Editor", wx.OK | wx.ICON_WARNING, self)

    def close(self, evt):
        self.on_destroy()
        self.Destroy()


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    scriptCategory = "Nemeth Editor"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.dialog = None
        self.capture_enabled = not globalVars.appArgs.secure
        if self.capture_enabled:
            inputCore.decide_executeGesture.register(self.capture)

    @script(description="Open the Nemeth to LaTeX editor", gesture="kb:NVDA+alt+=")
    def script_openEditor(self, gesture):
        if self.capture_enabled:
            wx.CallAfter(self.open_editor)

    def open_editor(self):
        if self.dialog:
            self.dialog.Raise()
            self.dialog.input.SetFocus()
            return
        gui.mainFrame.prePopup()
        try:
            self.dialog = EditorDialog(gui.mainFrame, self.forget_dialog)
            self.dialog.Show()
            self.dialog.input.SetFocus()
        finally:
            gui.mainFrame.postPopup()

    def forget_dialog(self):
        self.dialog = None

    def capture(self, gesture):
        dialog = self.dialog
        if not dialog or inputCore.manager.isInputHelpActive:
            return True
        focus = api.getFocusObject()
        if not focus or focus.windowHandle != dialog.input_handle or dialog.brf.GetValue():
            return True
        # Only unmodified typing gestures; preserve navigation and space chords.
        dots = getattr(gesture, "dots", None)
        space = getattr(gesture, "space", False)
        if not isinstance(dots, int) or dots < 0 or dots > 63 or (dots and space):
            return True
        if not dots and not space:
            return True
        wx.CallAfter(dialog.insert_cell, chr(0x2800 + dots) if dots else " ")
        return False

    def terminate(self):
        if self.capture_enabled:
            inputCore.decide_executeGesture.unregister(self.capture)
        if self.dialog:
            self.dialog.Close()
        super().terminate()
