# SIMULAB ARQUI: boceto a color + película de un diseño (casas\casa1 por defecto) en Windows con NVIDIA (Cycles + OptiX).
# Córrelo desde la carpeta de tu proyecto: lo que sale queda en .\simulab-arqui-out\<diseño>\
#   powershell -ExecutionPolicy Bypass -File "$HOME\.claude\skills\simulab-arqui\tools\render_pc.ps1" -Stills "0.4,3,6,9.5,11.8,14.5,21,29"
#   powershell -ExecutionPolicy Bypass -File "$HOME\.claude\skills\simulab-arqui\tools\render_pc.ps1"
# Opciones:
#   -House casas\casa1   la carpeta del diseño: primero se busca desde donde lo corres, luego dentro del skill
#   -Samples 96  -Res 1920x1080  -NoBlur  -Fast  -Stills "0.4,6,11.8"
#   -Assets C:\ruta\assets   usa una carpeta de texturas que ya tengas (si no, se bajan una vez a ~\.simulab-arqui\assets)
#   -Out C:\ruta             dónde guardar todo (por defecto .\simulab-arqui-out)
#   -NewPlan   vuelve a renderizar el boceto desde cero
#   -Redraw    vuelve a dibujar el boceto con las capas ya guardadas (segundos, sin render). Con -PlanOpts "--wash 0.5 --sat 1.4 --shadow 0.6"
#   -Extra     opciones para la película, por ejemplo -Extra "--sun_el 20 --sun 6.5" o -Extra "--sky hdri"
# Qué hace:
#   1. Baja las texturas CC0 si faltan.
#   2. Si falta el boceto, lo dibuja: planta cortada a 1.2 m, tinta, acuarela y etiquetas a mano.
#   3. Renderiza la película. Si la detienes y la vuelves a correr, sigue donde iba.
#   4. Arma el MP4. El timeline.json queda junto a los cuadros.
param(
    [string]$House = "casas\casa1",
    [int]$Samples = 96,
    [string]$Res = "1920x1080",
    [string]$Assets = "",
    [string]$Out = "",
    [switch]$NoBlur,
    [switch]$Fast,
    [switch]$NewPlan,
    [switch]$Redraw,
    [string]$PlanOpts = "",
    [string]$Extra = "",
    [string]$Stills = ""
)
$ErrorActionPreference = "Continue"  # Blender escribe avisos en stderr: que no detengan el script
$skill = Split-Path $PSScriptRoot -Parent
if ([System.IO.Path]::IsPathRooted($House)) { $houseDir = $House }
elseif (Test-Path (Join-Path (Join-Path (Get-Location) $House) "build.py")) { $houseDir = (Resolve-Path $House).Path }
else { $houseDir = Join-Path $skill $House }
if (-not (Test-Path (Join-Path $houseDir "build.py"))) { throw "No encontré build.py en $houseDir" }
$name = Split-Path $houseDir -Leaf
if (-not $Out) { $Out = Join-Path (Get-Location) "simulab-arqui-out" }
$work = Join-Path $Out $name
$film = Join-Path $work "film"
$logs = Join-Path $Out "logs"
New-Item -ItemType Directory -Force -Path $film, $logs | Out-Null

# Blender: el más nuevo instalado en Program Files
$blender = Get-ChildItem "C:\Program Files\Blender Foundation" -Recurse -Filter blender.exe -ErrorAction SilentlyContinue |
    Sort-Object FullName -Descending | Select-Object -First 1
if (-not $blender) { throw "No encontré blender.exe. Instala Blender 4.2 o más nuevo desde https://www.blender.org/download/ y vuelve a correr esto." }
$B = $blender.FullName
Write-Host "Blender: $B"
Write-Host "Diseño: $houseDir"
Write-Host "Salida: $work"

if ($Assets) { $env:SIMULAB_ARQUI_ASSETS = $Assets }
$assetDir = if ($env:SIMULAB_ARQUI_ASSETS) { $env:SIMULAB_ARQUI_ASSETS } else { Join-Path $HOME ".simulab-arqui\assets" }
$env:SIMULAB_ARQUI_OUT = $Out
$env:SIMULAB_ARQUI_KIT = Join-Path $skill "kit"   # un diseño copiado a tu proyecto usa el kit de este skill

# Que la PC no se duerma mientras este script corra (se libera solo al terminar)
Add-Type -Namespace SimulabArqui -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'
[void][SimulabArqui.Power]::SetThreadExecutionState([uint32]2147483649)  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED

try {
    # 1. Texturas y modelos CC0 de Poly Haven y ambientCG, solo si faltan (un diseno con plan.py revisa y baja solo lo suyo)
    if ((Test-Path (Join-Path $houseDir "plan.py")) -or -not (Test-Path (Join-Path $assetDir "assets.json"))) {
        Write-Host "Revisando texturas y modelos en $assetDir (baja solo lo que falte; la primera vez ~1.1 GB)..."
        & $B -b --factory-startup -P (Join-Path $houseDir "fetch_assets.py") 2>&1 | Tee-Object -FilePath (Join-Path $logs "fetch.log") |
            Select-String "assets|model|texture|hdri|ambientcg|FAILED|done"
    }

    # 2. El boceto a color: sale de la misma escena, así cada pieza cae justo sobre su dibujo
    $plan = Join-Path $work "plano_dibujo.png"
    $show = "cycles device|plan:|cut:|veg:|washes|drawn plan|Error|Traceback"
    $planArgs = @("--house", $houseDir, "--plan_out", $plan)
    if ($PlanOpts) { $planArgs += ($PlanOpts -split ' ' | Where-Object { $_ }) }
    if ($Redraw) {
        Write-Host "Redibujando el boceto con las capas guardadas..."
        & $B -b --factory-startup -P (Join-Path $skill "kit\plan_render.py") -- --redraw @planArgs 2>&1 |
            Tee-Object -FilePath (Join-Path $logs "plan_redraw.log") | Select-String $show
        if (-not $Stills) { Write-Host "Listo: revisa $plan"; return }
    }
    elseif ($NewPlan -or -not (Test-Path $plan)) {
        Write-Host "Dibujando el boceto a color: dos renders cenitales y luego tinta y acuarela..."
        & $B -b --factory-startup -P (Join-Path $skill "kit\plan_render.py") -- --ppm 100 --samples 48 --strict --keep_passes 1 @planArgs 2>&1 |
            Tee-Object -FilePath (Join-Path $logs "plan.log") | Select-String $show
    }

    # 3. La película
    $args_ = @("-b", "--factory-startup", "-P", (Join-Path $houseDir "film.py"), "--", "--res", $Res, "--samples", "$Samples",
               "--adaptive", "0.02", "--strict", "--plan", $plan, "--out", $film)
    if ($NoBlur) { $args_ += "--noblur" }
    if ($Fast) { $args_ += "--fast" }
    if ($Extra) { $args_ += ($Extra -split ' ' | Where-Object { $_ }) }
    if ($Stills) { $args_ += @("--stills", $Stills, "--tag", "_test") }
    Write-Host "Renderizando: $Res, $Samples samples$(if ($NoBlur) {', sin motion blur'})$(if ($Stills) {", solo $Stills"})"
    & $B @args_ 2>&1 | Tee-Object -FilePath (Join-Path $logs "film.log") |
        Select-String "cycles device|walk:|set up in|still |Saved:|rendered in|Error|Traceback"
    if ($Stills) { Write-Host "Listo: revisa $plan y $film\still_*_test.png"; return }

    # 4. El MP4
    $mp4 = Join-Path $work "$($name)_film.mp4"
    & $B -b --factory-startup -P (Join-Path $skill "kit\encode.py") -- --frames $film --out $mp4 2>&1 |
        Tee-Object -FilePath (Join-Path $logs "encode.log") | Select-String "encoded|Error"
    Write-Host "Listo: $mp4 (y $film\timeline.json)"
}
finally {
    [void][SimulabArqui.Power]::SetThreadExecutionState([uint32]2147483648)  # la PC ya puede dormirse
}
