# Jalankan build Mapwise sambil mengukur waktu, CPU (% total 8 thread) dan RAM puncak (python + ffmpeg).
param([Parameter(Mandatory)][string]$Spec, [string]$Encoder = 'qsv', [string]$Voice = '')
$py = 'D:\ShortsFactory\app\.venv\Scripts\python.exe'
$cores = [Environment]::ProcessorCount
$start = Get-Date
$argList = "-m mapwise.build `"$Spec`" --encoder $Encoder" + $(if ($Voice) { " --voice $Voice" } else { '' })
$p = Start-Process -FilePath $py -ArgumentList $argList -WorkingDirectory 'D:\ShortsFactory\app' -NoNewWindow -PassThru
$null = $p.Handle
$sw = [Diagnostics.Stopwatch]::StartNew()
$prev = @{}; $prevT = 0.0; $cpu = @(); $ramPeak = 0
while (-not $p.HasExited) {
    Start-Sleep -Milliseconds 500
    $procs = Get-Process python, ffmpeg -ErrorAction SilentlyContinue | Where-Object { $_.StartTime -ge $start.AddSeconds(-1) }
    $t = $sw.Elapsed.TotalSeconds; $used = 0.0; $ram = 0
    foreach ($q in $procs) {
        try {
            $c = $q.TotalProcessorTime.TotalSeconds
            if ($prev.ContainsKey($q.Id)) { $used += $c - $prev[$q.Id] } else { $used += $c }
            $prev[$q.Id] = $c; $ram += $q.WorkingSet64
        } catch { }
    }
    if ($t -gt $prevT) { $cpu += ($used / ($t - $prevT)) / $cores * 100 }
    $prevT = $t
    if ($ram -gt $ramPeak) { $ramPeak = $ram }
}
$p.WaitForExit(); $sw.Stop()
"exit={0} wall={1:N1}s cpu_avg={2:N1}% cpu_peak={3:N1}% ram_peak={4:N0}MB" -f $p.ExitCode, $sw.Elapsed.TotalSeconds,
    ($cpu | Measure-Object -Average).Average, ($cpu | Measure-Object -Maximum).Maximum, ($ramPeak / 1MB)
