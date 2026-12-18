param([ValidateSet('ASR','TTS','OCR')][string]$Mode)
$ErrorActionPreference='Stop'
if($Mode -eq 'OCR'){
 Add-Type -AssemblyName System.Runtime.WindowsRuntime
 $null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
 $null=[Windows.Storage.FileAccessMode,Windows.Storage,ContentType=WindowsRuntime]
 $null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
 $null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
 function Wait-Operation($op,[type]$kind){
  $cast=[System.WindowsRuntimeSystemExtensions].GetMethods()|Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation'+[char]96+'1'}|Select-Object -First 1
  $task=$cast.MakeGenericMethod($kind).Invoke($null,@($op))
  $task.GetAwaiter().GetResult()
 }
 $file=Wait-Operation ([Windows.Storage.StorageFile]::GetFileFromPathAsync((Resolve-Path -LiteralPath 'in.bin').Path)) ([Windows.Storage.StorageFile])
 $stream=Wait-Operation ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime])
 $decoder=Wait-Operation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
 $bitmap=Wait-Operation ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics.Imaging,ContentType=WindowsRuntime])
 $ocr=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
 $result=Wait-Operation ($ocr.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult,Windows.Foundation,ContentType=WindowsRuntime])
 $result.Text |Set-Content -Encoding UTF8 -LiteralPath out.txt
 $bitmap.Dispose()
 $stream.Dispose()
 exit 0
}
Add-Type -AssemblyName System.Speech
if($Mode -eq 'ASR'){
 $engine=New-Object System.Speech.Recognition.SpeechRecognitionEngine ([Globalization.CultureInfo]::GetCultureInfo('zh-CN'))
 $engine.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar))
 $engine.SetInputToWaveFile((Resolve-Path -LiteralPath in.bin).Path)
 $lines=@()
 while($true){
  try { $part=$engine.Recognize() } catch {
   if($lines.Count -gt 0 -and $_.Exception.InnerException -is [InvalidOperationException]){break}
   throw
  }
  if($null -eq $part){break}
  $lines+=$part.Text
 }
 $lines -join ' ' | Set-Content -LiteralPath out.txt -Encoding UTF8
 $engine.Dispose()
}else{
 $reader=New-Object System.Speech.Synthesis.SpeechSynthesizer
 $format=New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000,[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,[System.Speech.AudioFormat.AudioChannel]::Mono)
 $reader.SetOutputToWaveFile((Join-Path (Get-Location) 'out.wav'),$format)
 $reader.Speak((Get-Content -LiteralPath in.txt -Raw -Encoding UTF8))
 $reader.Dispose()
}
