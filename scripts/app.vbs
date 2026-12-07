' Win key -> minimal-editor (the Start-menu shortcut runs this file).
' build\launcher.exe (scripts\build-launcher.ps1) is the fast route; without it, e.g. right
' after a clone, PowerShell does the same thing, only slower.
Set shell = CreateObject("WScript.Shell")
Set files = CreateObject("Scripting.FileSystemObject")
repo = files.GetParentFolderName(files.GetParentFolderName(WScript.ScriptFullName))
launcher = repo & "\build\launcher.exe"
If files.FileExists(launcher) Then
    result = shell.Run("""" & launcher & """", 0, True)
Else
    result = shell.Run("pwsh.exe -NoProfile -ExecutionPolicy Bypass -File """ & repo & "\scripts\launch-editor.ps1""", 0, True)
End If
If result <> 0 Then
    MsgBox "The browser editor could not start. See .work\launch.log and .work\server.log in " & repo, 16, "minimal-editor Browser"
End If
WScript.Quit result
