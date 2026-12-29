# Windows synthetic OCR measurement. No external samples or fonts are distributed.
param([string]$Engine="$env:LOCALAPPDATA\DocForge\engine\forge\forge.exe")
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$cases=@{
    eng=@('This is a small library','The book is on the table','The sky is blue','We read every day')
    hin=@('यह एक छोटी सी किताब है','आज मौसम बहुत अच्छा है','भारत एक सुंदर देश है','हम हर दिन पढ़ते हैं')
    ori=@('ଏହା ଏକ ଛୋଟ ବହି','ଆଜି ଆକାଶ ନୀଳ ଅଛି','ଆମ ଦେଶ ଭାରତ','ଆମେ ପ୍ରତିଦିନ ପଢ଼ୁ')
}
$work=New-Item -Type Directory -Path (Join-Path '.local' ('ocr-'+[guid]::NewGuid()))
foreach($lang in $cases.Keys){
    $bitmap=[Drawing.Bitmap]::new(1600,600)
    $g=[Drawing.Graphics]::FromImage($bitmap)
    $font=[Drawing.Font]::new('Nirmala UI',62,[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel)
    if($font.Name -ne 'Nirmala UI'){throw 'Requires Nirmala UI'}
    try{
        $g.Clear([Drawing.Color]::White)
        $g.TextRenderingHint=[Drawing.Text.TextRenderingHint]::AntiAliasGridFit
        $y=30
        foreach($line in $cases[$lang]){
            $g.DrawString($line,$font,[Drawing.Brushes]::Black,60,$y)
            $y+=125
        }
        $file=Join-Path $work.FullName "$lang.png"
        $bitmap.Save($file,[Drawing.Imaging.ImageFormat]::Png)
    }finally{
        $font.Dispose()
        $g.Dispose()
        $bitmap.Dispose()
    }
    $request=@{op='OCR';lang=$lang;paths=@($file);folder=$work.FullName;dpi=144}
    $reply=($request|ConvertTo-Json -Compress|& $Engine)|ConvertFrom-Json
    if($reply.error){throw $reply.error}
    $actual=($reply.notes -split "\n",2)[1].Normalize() -split '\s+' |Where-Object {$_}
    $expected=($cases[$lang] -join ' ').Normalize() -split '\s+'
    $matches=0
    for($i=0;$i -lt $expected.Count;$i++){
        if($expected[$i] -ceq $actual[$i]){$matches++}
    }
    "$lang exact tokens at same position $matches/$($expected.Count), recognized $($actual.Count)"
    $actual -join ' '
}
