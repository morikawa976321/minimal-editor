Set shell = CreateObject("WScript.Shell")
Set files = CreateObject("Scripting.FileSystemObject")
repo = files.GetParentFolderName(WScript.ScriptFullName)
result = shell.Run("wscript.exe """ & repo & "\scripts\app.vbs""", 0, True)
WScript.Quit result
