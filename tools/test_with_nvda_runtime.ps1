# Separate process using installed NVDA's x64 Python. Leaves running NVDA alone.
param([string]$NvdaPath = 'C:\Program Files\NVDA')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$dllPath = Join-Path $NvdaPath 'python313.dll'
if (-not (Test-Path -LiteralPath $dllPath)) { throw 'NVDA Python 3.13 runtime not found.' }
$tempRoot = Join-Path ([IO.Path]::GetTempPath()) ('nemeth-tests-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $tempRoot | Out-Null
$launcher = @"
using System;
using System.IO;
using System.Text;
using System.Runtime.InteropServices;
class Runner {
    [DllImport("kernel32", CharSet=CharSet.Unicode)]
    static extern bool SetDllDirectory(string path);
    [DllImport(@"$dllPath", CharSet=CharSet.Unicode, CallingConvention=CallingConvention.Cdecl)]
    static extern void Py_SetPath(string path);
    [DllImport(@"$dllPath", CallingConvention=CallingConvention.Cdecl)]
    static extern void Py_Initialize();
    [DllImport(@"$dllPath", CallingConvention=CallingConvention.Cdecl)]
    static extern int PyRun_SimpleString(byte[] code);
    static int Main(string[] args) {
        SetDllDirectory(args[0]);
        Py_SetPath(args[0] + @"\library.zip;" + args[0] + ";" + args[1]);
        Py_Initialize();
        return PyRun_SimpleString(Encoding.UTF8.GetBytes(File.ReadAllText(args[2]) + "\0"));
    }
}
"@
$csPath = Join-Path $tempRoot 'Runner.cs'
$exePath = Join-Path $tempRoot 'Runner.exe'
$pyPath = Join-Path $tempRoot 'verify.py'
Set-Content -LiteralPath $csPath -Value $launcher -Encoding utf8
$code = @'
import unittest, pathlib, runpy, zipfile
suite = unittest.defaultTestLoader.discover('tests')
result = unittest.TextTestRunner(verbosity=2).run(suite)
assert result.wasSuccessful(), 'Tests failed'
for base in ('addon', 'tools', 'tests'):
    for path in pathlib.Path(base).rglob('*.py'):
        compile(path.read_text(encoding='utf-8-sig'), str(path), 'exec')
runpy.run_path('tools/build.py', run_name='__main__')
with zipfile.ZipFile('dist/nemethEditor-0.1.0.nvda-addon') as archive:
    assert 'manifest.ini' in archive.namelist()
    assert 'globalPlugins/nemethEditor/__init__.py' in archive.namelist()
    assert not any('__pycache__' in p for p in archive.namelist())
print('Syntax and package checks passed', flush=True)
'@
Set-Content -LiteralPath $pyPath -Value $code -Encoding utf8
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
& $compiler /nologo /platform:x64 "/out:$exePath" $csPath
if ($LASTEXITCODE -ne 0) { throw 'Could not compile runtime launcher.' }
Push-Location $projectRoot
try {
    & $exePath $NvdaPath $projectRoot $pyPath
    if ($LASTEXITCODE -ne 0) { throw 'Python verification failed.' }
} finally {
    Pop-Location
}
