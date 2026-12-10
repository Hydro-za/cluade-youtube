# Placeholder narration with the Windows built-in voice. Real videos use the owner's voiceover.
# usage: tts_placeholder.ps1 script.txt out.wav [rate -10..10]
param([string]$Script, [string]$Out, [int]$Rate = 2)
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoice('Microsoft Zira Desktop'); $s.Rate = $Rate
$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(48000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
$s.SetOutputToWaveFile((Resolve-Path -LiteralPath (Split-Path $Out -Parent)).Path + '\' + (Split-Path $Out -Leaf), $fmt)
$s.Speak((Get-Content -Raw -LiteralPath $Script)); $s.Dispose()
