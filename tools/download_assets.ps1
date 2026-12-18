# Tahap 4: unduh aset gratis (model Kokoro, Natural Earth, font Inter) ke Drive D, verifikasi SHA256 bila tersedia.
$ProgressPreference = 'SilentlyContinue'
$root = 'D:\ShortsFactory'
$items = @(
    @{ Url='https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin'; Out="$root\models\kokoro\voices-v1.0.bin"; Sha='bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d' },
    @{ Url='https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.onnx'; Out="$root\models\kokoro\kokoro-v1.0.onnx"; Sha='beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a' },
    @{ Url='https://naciscdn.org/naturalearth/50m/cultural/ne_50m_admin_0_countries.zip'; Out="$root\tools\_downloads\ne_50m_admin_0_countries.zip"; Sha=$null },
    @{ Url='https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip'; Out="$root\tools\_downloads\Inter-4.1.zip"; Sha=$null }
)
foreach ($it in $items) {
    New-Item -ItemType Directory -Force (Split-Path $it.Out) | Out-Null
    if (-not (Test-Path $it.Out)) {
        $t = Measure-Command { Invoke-WebRequest $it.Url -OutFile $it.Out -UseBasicParsing }
        Write-Output ("downloaded {0} in {1}s" -f (Split-Path $it.Out -Leaf), [int]$t.TotalSeconds)
    }
    $h = (Get-FileHash $it.Out -Algorithm SHA256).Hash.ToLower()
    $status = if (-not $it.Sha) { 'no published hash' } elseif ($h -eq $it.Sha) { 'SHA256 OK' } else { 'SHA256 MISMATCH' }
    Write-Output ("{0}  {1:N1} MB  {2}  {3}" -f (Split-Path $it.Out -Leaf), ((Get-Item $it.Out).Length/1MB), $h, $status)
}
# Ekstrak Natural Earth & Inter
$ne = "$root\assets\data\natural_earth"; New-Item -ItemType Directory -Force $ne | Out-Null
Expand-Archive "$root\tools\_downloads\ne_50m_admin_0_countries.zip" -DestinationPath $ne -Force
$ix = "$root\tools\_downloads\inter_x"; Expand-Archive "$root\tools\_downloads\Inter-4.1.zip" -DestinationPath $ix -Force
Get-ChildItem $ix -Recurse -File | Where-Object { $_.Name -match '^Inter-(Regular|Medium|SemiBold|Bold|ExtraBold|Black)\.ttf$|^LICENSE' } |
    ForEach-Object { Copy-Item $_.FullName "$root\assets\fonts\$($_.Name)" -Force }
Get-ChildItem "$root\assets\fonts", $ne | Select-Object FullName, Length | Format-Table -AutoSize
