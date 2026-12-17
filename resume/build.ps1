# Build the resume into resume/build/ (PDF + 300 dpi PNG). Run from anywhere: .\resume\build.ps1
$root = $PSScriptRoot
$buildDir = "$root\build"
New-Item -ItemType Directory -Force -Path $buildDir | Out-Null

Push-Location "$root\src"
try {
    for ($pass = 1; $pass -le 2; $pass++) {
        pdflatex -interaction=nonstopmode -output-directory="$buildDir" main.tex
        if ($LASTEXITCODE -ne 0) {
            exit $LASTEXITCODE
        }
    }
} finally {
    Pop-Location
}

pdftoppm -png -r 300 -singlefile "$buildDir\main.pdf" "$buildDir\main"
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}
