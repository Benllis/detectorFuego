<#
  FireWatch - demo.ps1
  Levanta todo el sistema para la demo, cada programa en su propia ventana de PowerShell:
    1. Backend            (firewatch-project-backend)   -> http://localhost:8100   (tambien sirve el mapa publico en /mapa/)
    2. Tunel Cloudflare   (para el celular)
    3. Escritorio         (firewatch-project-desktop)
    4. Camara             (firewatch-project-camara)
    5. Mapa 3D           (firewatch-project-mapa)       -> http://localhost:8080
  y abre en el navegador el mapa publico y el Mapa 3D.

  El mapa publico NO es un proceso aparte: lo sirve el backend. Por eso el script solo abre su direccion.

  Uso (desde la carpeta raiz del repositorio, FireWatch):
    powershell -ExecutionPolicy Bypass -File .\demo.ps1
    powershell -ExecutionPolicy Bypass -File .\demo.ps1 -CrearCiudadanoDemo     # ademas crea demo / demo-firewatch-1
    powershell -ExecutionPolicy Bypass -File .\demo.ps1 -SinCamara -SinMapa3D   # sin esas partes
    powershell -ExecutionPolicy Bypass -File .\demo.ps1 -Detener                # cierra lo que abrio este script

  Opciones: -SinTunel -SinCamara -SinEscritorio -SinMapa3D -SinNavegador
            -EntornoCamara "C:\ruta\a\Activate.ps1"   (entorno de Python de la camara; por defecto $HOME\.venv-camara)
#>
param(
  [switch]$SinTunel,
  [switch]$SinCamara,
  [switch]$SinEscritorio,
  [switch]$SinMapa3D,
  [switch]$SinNavegador,
  [switch]$CrearCiudadanoDemo,
  [switch]$Detener,
  [string]$EntornoCamara = ""
)

$ErrorActionPreference = 'Stop'
$raiz = $PSScriptRoot
if (-not $raiz) { $raiz = (Get-Location).Path }
$backend  = Join-Path $raiz 'firewatch-project-backend'
$desktop  = Join-Path $raiz 'firewatch-project-desktop'
$camara   = Join-Path $raiz 'firewatch-project-camara'
$mapa3d   = Join-Path $raiz 'firewatch-project-mapa'
$archivoPids = Join-Path $env:TEMP 'firewatch-demo-pids.txt'
$puertoBackend = 8100
$puertoMapa3d  = 8080
$puertoMetricas = 20241

function Titulo($t) { Write-Host ""; Write-Host "== $t" -ForegroundColor Cyan }
function Aviso($t)  { Write-Host "  [!] $t" -ForegroundColor Yellow }
function Listo($t)  { Write-Host "  [ok] $t" -ForegroundColor Green }

# ---------------------------------------------------------------- detener
if ($Detener) {
  Titulo 'Deteniendo lo que abrio demo.ps1'
  if (Test-Path $archivoPids) {
    foreach ($id in (Get-Content $archivoPids)) {
      if ($id -match '^\d+$') { cmd /c "taskkill /PID $id /T /F >nul 2>&1" | Out-Null }
    }
    Remove-Item $archivoPids -Force
    Listo 'Ventanas cerradas (backend, tunel, escritorio, camara y Mapa 3D).'
  } else {
    Aviso 'No hay ventanas registradas. Si quedo algo abierto, cierra las ventanas a mano (Ctrl+C).'
  }
  return
}

$pids = @()
function Abrir-Ventana([string]$titulo, [string]$carpeta, [string]$comando) {
  $carpetaSeg = $carpeta.Replace("'", "''")
  $tituloSeg  = $titulo.Replace("'", "''")
  $script = "`$host.UI.RawUI.WindowTitle = '$tituloSeg'; Set-Location -LiteralPath '$carpetaSeg'; $comando"
  $enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($script))
  $p = Start-Process powershell -ArgumentList @('-NoExit', '-ExecutionPolicy', 'Bypass', '-EncodedCommand', $enc) -PassThru
  $script:pids += $p.Id
  Set-Content -Path $archivoPids -Value $script:pids
  return $p
}

function Esperar-Puerto([int]$puerto, [int]$segundos) {
  $fin = (Get-Date).AddSeconds($segundos)
  while ((Get-Date) -lt $fin) {
    try {
      $c = New-Object Net.Sockets.TcpClient
      $c.Connect('127.0.0.1', $puerto)
      $c.Close()
      return $true
    } catch { Start-Sleep -Milliseconds 700 }
  }
  return $false
}

function Obtener-UrlTunel([int]$segundos) {
  $fin = (Get-Date).AddSeconds($segundos)
  while ((Get-Date) -lt $fin) {
    try {
      $r = Invoke-RestMethod -Uri "http://127.0.0.1:$puertoMetricas/quicktunnel" -TimeoutSec 3
      if ($r.hostname) {
        $h = [string]$r.hostname
        if ($h -notmatch '^https?://') { $h = "https://$h" }
        return $h
      }
    } catch { }
    Start-Sleep -Seconds 1
  }
  return $null
}

# ---------------------------------------------------------------- revision previa
Titulo 'Revision previa'
if (-not (Test-Path (Join-Path $backend '.venv\Scripts\Activate.ps1'))) {
  throw "Falta el entorno del backend (firewatch-project-backend\.venv). Ver GUIA_MONTAJE_DEMO.md, paso 4.1."
}
$envBackend = Join-Path $backend '.env'
if (-not (Test-Path $envBackend)) {
  throw "Falta firewatch-project-backend\.env (copia .env.example a .env y completa las claves). Ver GUIA_MONTAJE_DEMO.md, paso 4.1."
}
$lineas = Get-Content $envBackend
$https = $false
$cert = ''
foreach ($l in $lineas) {
  if ($l -match '^\s*FIREWATCH_SSL_CERT\s*=\s*(.+?)\s*$') { $https = $true; $cert = $Matches[1] }
}
if ($cert -and -not [IO.Path]::IsPathRooted($cert)) { $cert = Join-Path $backend $cert }
$esquema = 'http'
if ($https) {
  $esquema = 'https'
  Aviso "El .env del backend usa HTTPS directo (FIREWATCH_SSL_CERT). El script lo respeta, pero la camara debe tener su .env con FIREWATCH_API_URL=https://localhost:$puertoBackend y FIREWATCH_CA_BUNDLE."
}
foreach ($l in $lineas) {
  if ($l -match '^\s*FIREWATCH_CORS\s*=\s*(.*)$' -and $Matches[1] -notmatch 'capacitor://localhost') {
    Aviso 'FIREWATCH_CORS esta definido sin capacitor://localhost ni https://localhost: la app movil quedara bloqueada ("No hay conexion con el servidor"). Borra esa linea del .env.'
  }
}
$tieneNasa = $false; $tieneTomtom = $false
foreach ($l in $lineas) {
  if ($l -match '^\s*FIRMS_MAP_KEY\s*=\s*(\S+)' -and $Matches[1] -ne 'tu_clave_de_nasa') { $tieneNasa = $true }
  if ($l -match '^\s*TOMTOM_KEY\s*=\s*(\S+)' -and $Matches[1] -ne 'tu_clave_de_tomtom') { $tieneTomtom = $true }
}
if (-not $tieneNasa)   { Aviso 'Falta FIRMS_MAP_KEY en el .env del backend: los focos de la NASA no se veran en el mapa publico.' }
if (-not $tieneTomtom) { Aviso 'Falta TOMTOM_KEY en el .env del backend: el trafico no se vera en el mapa publico.' }
if (-not (Test-Path (Join-Path $raiz 'firewatch-project-mapa\data\bomberos\stations.json'))) {
  Aviso 'Falta firewatch-project-mapa\data\bomberos (no viene en Git): "Cerca de este foco" no mostrara companias ni grifos.'
}

$cloudflared = $null
if (-not $SinTunel) {
  $cmd = Get-Command cloudflared -ErrorAction SilentlyContinue
  if ($cmd) { $cloudflared = $cmd.Source }
  else {
    foreach ($ruta in @('C:\Program Files (x86)\cloudflared\cloudflared.exe', 'C:\Program Files\cloudflared\cloudflared.exe')) {
      if (Test-Path $ruta) { $cloudflared = $ruta; break }
    }
  }
  if (-not $cloudflared) { Aviso 'No encontre cloudflared (winget install Cloudflare.cloudflared). Sigo sin tunel.'; $SinTunel = $true }
}

# ---------------------------------------------------------------- 1. backend
Titulo '1. Backend'
if (Esperar-Puerto $puertoBackend 1) {
  Aviso "Ya hay algo escuchando en el puerto $puertoBackend (probablemente el backend de una ejecucion anterior). No lo abro de nuevo."
} else {
  Abrir-Ventana 'FireWatch - Backend' $backend '. .\.venv\Scripts\Activate.ps1; $env:FIREWATCH_PROXY_CONFIAR="1"; python -m app.servidor' | Out-Null
  Write-Host "  Esperando a que el backend responda en el puerto $puertoBackend (puede tardar hasta un minuto)..."
  if (-not (Esperar-Puerto $puertoBackend 90)) {
    throw 'El backend no respondio en 90 segundos. Mira su ventana: ahi esta el error (casi siempre falta activar el .venv o instalar requirements.txt).'
  }
}
Listo "Backend listo: ${esquema}://localhost:$puertoBackend   (mapa publico: ${esquema}://localhost:$puertoBackend/mapa/)"

if ($CrearCiudadanoDemo) {
  # Se hace DESPUES de arrancar el backend: con la base vacia, el backend crea 'admin' solo si no hay ningun usuario.
  Titulo 'Usuario ciudadano de prueba'
  Push-Location $backend
  try { & (Join-Path $backend '.venv\Scripts\python.exe') 'tools\crear_ciudadano_demo.py' } finally { Pop-Location }
}

# ---------------------------------------------------------------- 2. tunel
$urlTunel = $null
if (-not $SinTunel) {
  Titulo '2. Tunel de Cloudflare (para el celular)'
  $destino = "${esquema}://localhost:$puertoBackend"
  $extra = ''
  if ($https) { $extra = ' --no-tls-verify' }
  Abrir-Ventana 'FireWatch - Tunel' $raiz ('& "' + $cloudflared + '" tunnel --metrics 127.0.0.1:' + $puertoMetricas + ' --url ' + $destino + $extra) | Out-Null
  Write-Host '  Esperando la direccion del tunel...'
  $urlTunel = Obtener-UrlTunel 45
  if ($urlTunel) {
    try { Set-Clipboard -Value $urlTunel } catch { }
    Listo "Tunel listo: $urlTunel   (copiada al portapapeles)"
  } else {
    Aviso 'No pude leer la direccion automaticamente. Copiala de la ventana "FireWatch - Tunel" (la linea https://....trycloudflare.com).'
  }
}

# ---------------------------------------------------------------- 3. escritorio
if (-not $SinEscritorio) {
  Titulo '3. Escritorio (operador)'
  if (-not (Test-Path (Join-Path $desktop '.venv\Scripts\Activate.ps1'))) {
    Aviso 'Falta firewatch-project-desktop\.venv (python -m venv .venv; pip install -r requirements.txt). Salto el escritorio.'
  } else {
    $pre = ''
    if ($https) { $pre = '$env:FIREWATCH_API="https://localhost:' + $puertoBackend + '"; $env:FIREWATCH_CA_BUNDLE="' + $cert + '"; ' }
    Abrir-Ventana 'FireWatch - Escritorio' $desktop ($pre + '. .\.venv\Scripts\Activate.ps1; python main.py') | Out-Null
    Listo 'Escritorio abierto (inicia sesion con admin).'
  }
}

# ---------------------------------------------------------------- 4. camara
if (-not $SinCamara) {
  Titulo '4. Camara'
  if (-not (Test-Path (Join-Path $camara '.env'))) {
    Aviso 'Falta firewatch-project-camara\.env (FIREWATCH_API_URL y FIREWATCH_KEY_CAM_1). La camara abriria sin enviar alertas. Ver GUIA_MONTAJE_DEMO.md, pasos 4.2 y 4.3.'
  }
  $activar = $EntornoCamara
  if (-not $activar) { $activar = Join-Path $HOME '.venv-camara\Scripts\Activate.ps1' }
  if (-not (Test-Path $activar)) { $activar = Join-Path $camara '.venv\Scripts\Activate.ps1' }
  $comandoCamara = 'python main_multicamera.py'
  if (Test-Path $activar) { $comandoCamara = '. "' + $activar + '"; ' + $comandoCamara }
  else { Aviso 'No encontre el entorno de Python de la camara; uso el Python del sistema. Si falla, usa -EntornoCamara "ruta\Activate.ps1".' }
  Abrir-Ventana 'FireWatch - Camara' $camara $comandoCamara | Out-Null
  Listo 'Camara abierta (el panel debe decir "Backend: conectado").'
}

# ---------------------------------------------------------------- 5. Mapa 3D
$mapa3dArriba = $false
if (-not $SinMapa3D) {
  Titulo '5. Mapa 3D (simulacion y rutas)'
  if (-not (Test-Path (Join-Path $mapa3d 'server.py'))) {
    Aviso 'No encontre firewatch-project-mapa\server.py. Salto el Mapa 3D.'
  } else {
    if (-not (Test-Path (Join-Path $mapa3d '.env'))) { Aviso 'Falta firewatch-project-mapa\.env (claves de NASA y TomTom): el Mapa 3D abrira con menos capas.' }
    Abrir-Ventana 'FireWatch - Mapa 3D' $mapa3d 'python server.py' | Out-Null
    $mapa3dArriba = Esperar-Puerto $puertoMapa3d 30
    if ($mapa3dArriba) { Listo "Mapa 3D listo: http://localhost:$puertoMapa3d   (inicia sesion con admin en el panel Alertas)" }
    else { Aviso "El Mapa 3D no respondio en el puerto $puertoMapa3d; mira su ventana." }
  }
}

# ---------------------------------------------------------------- navegador
if (-not $SinNavegador) {
  Titulo 'Navegador'
  Start-Process "${esquema}://localhost:$puertoBackend/mapa/"
  if ($mapa3dArriba) { Start-Process "http://localhost:$puertoMapa3d" }
  Listo 'Abiertos el mapa publico y el Mapa 3D.'
}

# ---------------------------------------------------------------- resumen
Titulo 'Resumen'
Write-Host "  Mapa publico : ${esquema}://localhost:$puertoBackend/mapa/"
if ($mapa3dArriba) { Write-Host "  Mapa 3D      : http://localhost:$puertoMapa3d" }
Write-Host '  Escritorio   : inicia sesion con admin y la clave de ADMIN_PASSWORD'
if ($urlTunel) {
  Write-Host "  Celular      : en la app toca 'Servidor' y pega  $urlTunel   (sin / al final)"
  Write-Host "  Prueba       : en el celular abre  $urlTunel/publico/estado  (debe mostrar un JSON)"
}
Write-Host ''
Write-Host '  Para limpiar alertas viejas de pruebas:  cd firewatch-project-backend; .\.venv\Scripts\Activate.ps1; python tools\limpiar_pendientes.py'
Write-Host '  Para apagar todo:  powershell -ExecutionPolicy Bypass -File .\demo.ps1 -Detener'
Write-Host '  OJO: mientras el tunel este encendido, el backend es accesible desde internet. Apagalo al terminar.' -ForegroundColor Yellow
