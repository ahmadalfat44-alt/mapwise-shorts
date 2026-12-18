# Tahap 2 - uji render 10 detik 1080x1920 30fps
# Mengukur waktu render, CPU (rata-rata/puncak, % dari seluruh CPU), RAM puncak ffmpeg,
# ukuran file, ffprobe, SSIM/PSNR terhadap sumber lossless (FFV1), dan 1 frame PNG.
param(
    [string]$Bin = 'D:\ShortsFactory\tools\ffmpeg\bin',
    [string]$Out = 'D:\ShortsFactory\renders\draft',
    [string]$LogDir = 'D:\ShortsFactory\logs'
)
# 'Continue': di PowerShell 5.1 stderr ffmpeg (log normal) dianggap error bila 'Stop'
$ErrorActionPreference = 'Continue'
$ffmpeg  = Join-Path $Bin 'ffmpeg.exe'
$ffprobe = Join-Path $Bin 'ffprobe.exe'
$cores   = [Environment]::ProcessorCount
$font    = 'C\:/Windows/Fonts/arial.ttf'

function Invoke-Measured([string]$Name, [string]$ArgString) {
    $errLog = Join-Path $LogDir "ffmpeg_$Name.log"
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $p = Start-Process -FilePath $ffmpeg -ArgumentList $ArgString -NoNewWindow -PassThru `
         -RedirectStandardError $errLog -RedirectStandardOutput "$errLog.out"
    $null = $p.Handle  # agar ExitCode tersedia
    $samples = @(); $peakMem = 0
    $prevCpu = [TimeSpan]::Zero; $prevT = 0.0
    while (-not $p.HasExited) {
        Start-Sleep -Milliseconds 500
        try {
            $p.Refresh()
            $cpu = $p.TotalProcessorTime; $t = $sw.Elapsed.TotalSeconds
            if ($t -gt $prevT) {
                $samples += (($cpu - $prevCpu).TotalSeconds / ($t - $prevT)) / $cores * 100
            }
            $prevCpu = $cpu; $prevT = $t
            if ($p.WorkingSet64 -gt $peakMem) { $peakMem = $p.WorkingSet64 }
        } catch { }
    }
    $p.WaitForExit(); $sw.Stop()
    try { $peakMem = [Math]::Max($peakMem, $p.PeakWorkingSet64) } catch { }
    [pscustomobject]@{
        Name      = $Name
        ExitCode  = $p.ExitCode
        Seconds   = [Math]::Round($sw.Elapsed.TotalSeconds, 2)
        CpuAvgPct = if ($samples) { [Math]::Round(($samples | Measure-Object -Average).Average, 1) } else { $null }
        CpuPeakPct= if ($samples) { [Math]::Round(($samples | Measure-Object -Maximum).Maximum, 1) } else { $null }
        RamPeakMB = [Math]::Round($peakMem / 1MB, 1)
        Command   = "ffmpeg $ArgString"
        Log       = $errLog
    }
}

function Get-Probe([string]$File) {
    $j = & $ffprobe -v error -show_entries 'format=duration,bit_rate,size:stream=codec_type,codec_name,profile,width,height,r_frame_rate,pix_fmt,sample_rate,bit_rate' -of json $File | ConvertFrom-Json
    $v = $j.streams | Where-Object codec_type -eq 'video' | Select-Object -First 1
    $a = $j.streams | Where-Object codec_type -eq 'audio' | Select-Object -First 1
    [pscustomobject]@{
        Resolution = "$($v.width)x$($v.height)"; Fps = $v.r_frame_rate; VCodec = "$($v.codec_name) ($($v.profile))"
        PixFmt = $v.pix_fmt; ACodec = if ($a) { "$($a.codec_name) $($a.sample_rate)Hz" } else { '-' }
        Duration = [Math]::Round([double]$j.format.duration, 3)
        TotalKbps = [Math]::Round([double]$j.format.bit_rate / 1000)
        VideoKbps = if ($v.bit_rate) { [Math]::Round([double]$v.bit_rate / 1000) } else { $null }
        SizeMB = [Math]::Round([double]$j.format.size / 1MB, 2)
    }
}

function Get-Quality([string]$Enc, [string]$Ref, [string]$Name) {
    $log = Join-Path $LogDir "quality_$Name.log"
    & $ffmpeg -hide_banner -nostats -i $Enc -i $Ref -lavfi '[0:v]split[a][b];[1:v]split[c][d];[a][c]ssim;[b][d]psnr' -f null - 2> $log
    $txt = Get-Content $log -Raw
    $ssim = if ($txt -match 'SSIM .*All:([0-9.]+)') { [double]$Matches[1] } else { $null }
    $psnr = if ($txt -match 'PSNR .*average:([0-9.inf]+)') { $Matches[1] } else { $null }
    [pscustomobject]@{ SSIM = $ssim; PSNR_dB = $psnr }
}

$srcA = "-f lavfi -i testsrc2=size=1080x1920:rate=30:duration=10 -f lavfi -i sine=frequency=440:sample_rate=48000:duration=10"
$vfC  = "drawtext=fontfile='$font':text='ShortsFactory':fontsize=120:fontcolor=white:borderw=6:bordercolor=black:x=(w-text_w)/2:y=h*0.35+80*sin(2*PI*t/5)," +
        "drawtext=fontfile='$font':text='Uji render 1080x1920':fontsize=64:fontcolor=yellow:x=(w-text_w)/2:y=h*0.55," +
        "drawtext=fontfile='$font':text='%{pts\:hms}':fontsize=72:fontcolor=white:x=(w-text_w)/2:y=h*0.70"
$srcC = "-f lavfi -i color=c=0x1e3a8a:size=1080x1920:rate=30:duration=10 -f lavfi -i sine=frequency=330:sample_rate=48000:duration=10"
$aEnc = "-c:a aac -ar 48000 -b:a 192k"

$tests = @(
    @{ Name='A_testsrc2_libx264'; Args="-y -hide_banner $srcA -c:v libx264 -preset veryfast -b:v 8M -maxrate 8M -bufsize 16M -pix_fmt yuv420p $aEnc -movflags +faststart -shortest `"$Out\A_testsrc2_libx264.mp4`""; RefArgs="-y -hide_banner -f lavfi -i testsrc2=size=1080x1920:rate=30:duration=10 -c:v ffv1 -pix_fmt yuv420p `"$Out\ref_A_testsrc2.mkv`""; Ref="$Out\ref_A_testsrc2.mkv" },
    @{ Name='B_testsrc2_h264_qsv'; Args="-y -hide_banner $srcA -vf format=nv12 -c:v h264_qsv -b:v 8M -maxrate 8M $aEnc -movflags +faststart -shortest `"$Out\B_testsrc2_h264_qsv.mp4`""; Ref="$Out\ref_A_testsrc2.mkv" },
    @{ Name='C_text_libx264'; Args="-y -hide_banner $srcC -vf `"$vfC`" -c:v libx264 -preset veryfast -b:v 8M -maxrate 8M -bufsize 16M -pix_fmt yuv420p $aEnc -movflags +faststart -shortest `"$Out\C_text_libx264.mp4`""; RefArgs="-y -hide_banner -f lavfi -i color=c=0x1e3a8a:size=1080x1920:rate=30:duration=10 -vf `"$vfC`" -c:v ffv1 -pix_fmt yuv420p `"$Out\ref_C_text.mkv`""; Ref="$Out\ref_C_text.mkv" }
)

$results = @()
foreach ($t in $tests) {
    Write-Host "== $($t.Name)"
    if ($t.RefArgs -and -not (Test-Path $t.Ref)) { $null = Invoke-Measured ("ref_" + $t.Name) $t.RefArgs }
    $r = Invoke-Measured $t.Name $t.Args
    $file = "$Out\$($t.Name).mp4"
    $ok = ($r.ExitCode -eq 0) -and (Test-Path $file) -and ((Get-Item $file).Length -gt 0)
    $probe = $null; $q = $null; $png = $null; $err = $null
    if ($ok) {
        $probe = Get-Probe $file
        $q = Get-Quality $file $t.Ref $t.Name
        $png = "$Out\$($t.Name)_frame5s.png"
        & $ffmpeg -y -hide_banner -loglevel error -ss 5 -i $file -frames:v 1 $png
    } else {
        $err = (Get-Content $r.Log | Where-Object { $_ -match 'error|fail|unsupported|not|cannot' -and $_ -notmatch '^\s*(lib|built|configuration)' } | Select-Object -Last 6) -join ' | '
        if (Test-Path $file) { Remove-Item $file }
    }
    $results += [pscustomobject]@{ Run = $r; Ok = $ok; Probe = $probe; Quality = $q; Frame = $png; Error = $err }
}
$results | ConvertTo-Json -Depth 5 | Set-Content -Encoding utf8 (Join-Path $LogDir 'render_test_results.json')
$results | ForEach-Object {
    [pscustomobject]@{ Test=$_.Run.Name; Ok=$_.Ok; Sec=$_.Run.Seconds; CpuAvg=$_.Run.CpuAvgPct; CpuPeak=$_.Run.CpuPeakPct; RamMB=$_.Run.RamPeakMB;
        Res=$_.Probe.Resolution; Fps=$_.Probe.Fps; Codec=$_.Probe.VCodec; Dur=$_.Probe.Duration; Kbps=$_.Probe.TotalKbps; MB=$_.Probe.SizeMB;
        SSIM=$_.Quality.SSIM; PSNR=$_.Quality.PSNR_dB; Err=$_.Error }
} | Format-List
