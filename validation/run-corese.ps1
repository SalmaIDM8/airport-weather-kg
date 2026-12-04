param(
    [string]$CoreseHome = '',
    [string]$JavaExecutable = '',
    [string]$QueryFile = ''
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
if (-not $CoreseHome) {
    $CoreseHome = if ($env:CORESE_HOME) { $env:CORESE_HOME } else { Join-Path $env:ProgramFiles 'Corese GUI' }
}
if (-not $JavaExecutable) { $JavaExecutable = $env:JAVA_EXECUTABLE }
$coreseApp = Join-Path $CoreseHome 'app'
if (-not (Test-Path -LiteralPath (Join-Path $coreseApp 'corese-core-4.6.5.jar'))) {
    throw "Corese 4.6.5 introuvable dans $coreseApp. Aucun telechargement automatique."
}
# Keep the GUI jar out: its logging configuration writes files in the working directory.
$coreseJars = Get-ChildItem -LiteralPath $coreseApp -Filter '*.jar' -File |
    Where-Object { $_.Name -notlike 'corese-gui-*' }
$coreseClassPath = ($coreseJars.FullName -join [IO.Path]::PathSeparator)
if (-not $JavaExecutable) {
    $bundledJava = Join-Path $CoreseHome 'runtime\bin\java.exe'
    if (Test-Path -LiteralPath $bundledJava) {
        $JavaExecutable = $bundledJava
    } else {
        $JavaExecutable = (Get-Command java -ErrorAction Stop).Source
    }
}
$javaArguments = @(
    '-Xmx2g', '-Dfile.encoding=UTF-8', '-Djava.awt.headless=true',
    '--class-path', $coreseClassPath,
    (Join-Path $PSScriptRoot 'ValidateRdf.java'), $projectRoot
)
if ($QueryFile) {
    $javaArguments += (Resolve-Path -LiteralPath $QueryFile).Path
}
& $JavaExecutable @javaArguments
if ($LASTEXITCODE -ne 0) {
    throw "Validation Corese en echec (code $LASTEXITCODE). Voir validation/report.json si disponible."
}
