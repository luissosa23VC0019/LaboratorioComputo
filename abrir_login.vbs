Option Explicit

Dim fso, shell, appRoot, pythonExe, pythonw, serverScript, initScript, xamppConfigScript, envPath, dbHost, dbPort, url
Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

appRoot = fso.GetParentFolderName(WScript.ScriptFullName)
pythonExe = ResolvePythonExe(appRoot)
pythonw = ResolvePythonw(appRoot)
serverScript = appRoot & "\app\servidor.py"
initScript = appRoot & "\app\scripts\init_database.py"
xamppConfigScript = appRoot & "\app\scripts\configure_xampp.py"
envPath = appRoot & "\app\.env"
dbHost = "127.0.0.1"
dbPort = "3307"
url = "http://127.0.0.1:5000/logout"

If WScript.Arguments.Count > 0 Then
    If LCase(WScript.Arguments(0)) = "/stop" Then
        StopServer serverScript
        WScript.Quit 0
    End If
End If

If pythonExe = "" Or pythonw = "" Then
    MsgBox "No se encontro Python en:" & vbCrLf & _
        appRoot & "\Python\python.exe" & vbCrLf & _
        appRoot & "\Python\pythonw.exe" & vbCrLf & _
        appRoot & "\Python\Scripts\python.exe" & vbCrLf & _
        appRoot & "\Python\Scripts\pythonw.exe", vbCritical, "Laboratorio Computo"
    WScript.Quit 1
End If

If Not fso.FileExists(serverScript) Then
    MsgBox "No se encontro el servidor en: " & serverScript, vbCritical, "Laboratorio Computo"
    WScript.Quit 1
End If

ConfigureXamppEnvironment
dbHost = ReadEnvValue(envPath, "MYSQL_HOST", "127.0.0.1")
dbPort = NormalizePort(ReadEnvValue(envPath, "MYSQL_PORT", "3307"), "3307")

If Not WaitForTcp(dbHost, dbPort, 1500) Then
    StartXamppMySQL
    If Not WaitForTcp(dbHost, dbPort, 45000) Then
        MsgBox "No se pudo iniciar MySQL/XAMPP en " & dbHost & ":" & dbPort & "." & vbCrLf & _
            "Abre XAMPP manualmente y verifica que MySQL este iniciado.", vbCritical, "Laboratorio Computo"
        WScript.Quit 1
    End If
End If

If fso.FileExists(initScript) Then
    If shell.Run("""" & pythonExe & """ """ & initScript & """", 0, True) <> 0 Then
        MsgBox "MySQL inicio, pero no se pudo preparar la base de datos." & vbCrLf & _
            "Revisa el archivo: " & appRoot & "\logs\init_database.log", vbCritical, "Laboratorio Computo"
        WScript.Quit 1
    End If
End If

If Not IsServerRunning(serverScript) Then
    shell.Run """" & pythonw & """ """ & serverScript & """", 0, False
    If Not WaitForTcp("127.0.0.1", "5000", 15000) Then
        MsgBox "El servidor de Laboratorio Computo no respondio en http://127.0.0.1:5000/.", vbCritical, "Laboratorio Computo"
        WScript.Quit 1
    End If
End If

shell.Run url, 1, False

Function ResolvePythonExe(root)
    Dim candidates, candidate
    candidates = Array(root & "\Python\python.exe", root & "\Python\Scripts\python.exe")

    ResolvePythonExe = ""
    For Each candidate In candidates
        If fso.FileExists(candidate) Then
            ResolvePythonExe = candidate
            Exit Function
        End If
    Next
End Function

Function ResolvePythonw(root)
    Dim candidates, candidate
    candidates = Array(root & "\Python\pythonw.exe", root & "\Python\Scripts\pythonw.exe")

    ResolvePythonw = ""
    For Each candidate In candidates
        If fso.FileExists(candidate) Then
            ResolvePythonw = candidate
            Exit Function
        End If
    Next
End Function

Function ReadEnvValue(filePath, key, fallback)
    Dim file, line, pos, name, value

    ReadEnvValue = fallback
    If Not fso.FileExists(filePath) Then
        Exit Function
    End If

    Set file = fso.OpenTextFile(filePath, 1, False)
    Do Until file.AtEndOfStream
        line = Trim(file.ReadLine)
        If line <> "" And Left(line, 1) <> "#" Then
            pos = InStr(line, "=")
            If pos > 0 Then
                name = Trim(Left(line, pos - 1))
                If StrComp(name, key, vbTextCompare) = 0 Then
                    value = Trim(Mid(line, pos + 1))
                    ReadEnvValue = Unquote(value)
                    file.Close
                    Exit Function
                End If
            End If
        End If
    Loop
    file.Close
End Function

Function Unquote(value)
    If Len(value) >= 2 Then
        If (Left(value, 1) = """" And Right(value, 1) = """") Or (Left(value, 1) = "'" And Right(value, 1) = "'") Then
            Unquote = Mid(value, 2, Len(value) - 2)
            Exit Function
        End If
    End If
    Unquote = value
End Function

Function NormalizePort(value, fallback)
    If IsNumeric(value) Then
        NormalizePort = CStr(CLng(value))
    Else
        NormalizePort = fallback
    End If
End Function

Sub ConfigureXamppEnvironment()
    If pythonExe = "" Then
        Exit Sub
    End If

    If Not fso.FileExists(xamppConfigScript) Then
        Exit Sub
    End If

    shell.Run """" & pythonExe & """ """ & xamppConfigScript & """", 0, True
End Sub

Sub StartXamppMySQL()
    Dim xamppRoot, starter
    xamppRoot = FindXamppRoot()

    If xamppRoot = "" Then
        Exit Sub
    End If

    starter = xamppRoot & "\mysql_start.bat"
    If fso.FileExists(starter) Then
        shell.Run """" & starter & """", 0, False
        Exit Sub
    End If

    starter = xamppRoot & "\xampp_start.exe"
    If fso.FileExists(starter) Then
        shell.Run """" & starter & """", 0, False
    End If
End Sub

Function FindXamppRoot()
    Dim configured, candidates, candidate

    configured = Trim(ReadEnvValue(envPath, "XAMPP_ROOT", ""))
    If configured <> "" Then
        configured = TrimTrailingSlash(configured)
        If fso.FileExists(configured & "\mysql_start.bat") Or fso.FileExists(configured & "\xampp_start.exe") Then
            FindXamppRoot = configured
            Exit Function
        End If
    End If

    candidates = Array("C:\xampp", "D:\xampp", "C:\XAMPP", "D:\XAMPP")
    FindXamppRoot = ""
    For Each candidate In candidates
        If fso.FileExists(candidate & "\mysql_start.bat") Or fso.FileExists(candidate & "\xampp_start.exe") Then
            FindXamppRoot = candidate
            Exit Function
        End If
    Next
End Function

Function TrimTrailingSlash(value)
    Do While Len(value) > 3 And (Right(value, 1) = "\" Or Right(value, 1) = "/")
        value = Left(value, Len(value) - 1)
    Loop
    TrimTrailingSlash = value
End Function

Function WaitForTcp(host, port, timeoutMs)
    Dim started
    started = Timer
    WaitForTcp = False

    Do
        If IsTcpOpen(host, port) Then
            WaitForTcp = True
            Exit Function
        End If
        WScript.Sleep 1000
    Loop While ElapsedMs(started) < timeoutMs
End Function

Function ElapsedMs(started)
    Dim diff
    diff = Timer - started
    If diff < 0 Then
        diff = diff + 86400
    End If
    ElapsedMs = diff * 1000
End Function

Function IsTcpOpen(host, port)
    Dim ps, command, result

    ps = "$client = New-Object Net.Sockets.TcpClient; " & _
        "$async = $client.BeginConnect('" & EscapePowerShellValue(host) & "', " & CLng(port) & ", $null, $null); " & _
        "if ($async.AsyncWaitHandle.WaitOne(700)) { " & _
        "try { $client.EndConnect($async); $client.Close(); exit 0 } " & _
        "catch { if ($client) { $client.Close() }; exit 1 } " & _
        "} else { $client.Close(); exit 1 }"

    command = "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -Command " & Chr(34) & ps & Chr(34)
    result = shell.Run(command, 0, True)
    IsTcpOpen = (result = 0)
End Function

Function EscapePowerShellValue(value)
    EscapePowerShellValue = Replace(value, "'", "''")
End Function

Function IsServerRunning(scriptPath)
    Dim wmi, processes, process
    On Error Resume Next
    Set wmi = GetObject("winmgmts:\\.\root\cimv2")
    Set processes = wmi.ExecQuery("SELECT CommandLine FROM Win32_Process WHERE Name='pythonw.exe' OR Name='python.exe'")

    IsServerRunning = False
    For Each process In processes
        If InStr(1, process.CommandLine, scriptPath, vbTextCompare) > 0 Then
            IsServerRunning = True
            Exit Function
        End If
    Next
End Function

Sub StopServer(scriptPath)
    Dim wmi, processes, process
    On Error Resume Next
    Set wmi = GetObject("winmgmts:\\.\root\cimv2")
    Set processes = wmi.ExecQuery("SELECT ProcessId, CommandLine FROM Win32_Process WHERE Name='pythonw.exe' OR Name='python.exe'")

    For Each process In processes
        If InStr(1, process.CommandLine, scriptPath, vbTextCompare) > 0 Then
            process.Terminate()
        End If
    Next
End Sub
