' Launch Sumarizer GUI without a console window.
' Prefer this script for Desktop / Start Menu shortcuts.
Option Explicit

Dim fso, sh, scriptDir, root, bat
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")

scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
root = fso.GetParentFolderName(scriptDir)
bat = fso.BuildPath(scriptDir, "launch_gui.bat")

If Not fso.FileExists(bat) Then
  MsgBox "Missing launch_gui.bat next to launch_gui.vbs", vbCritical, "Sumarizer"
  WScript.Quit 1
End If

sh.CurrentDirectory = root
' 0 = hide window; False = do not wait
sh.Run """" & bat & """", 0, False
